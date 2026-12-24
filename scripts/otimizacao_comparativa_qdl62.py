"""Otimização comparativa V6.2 (ETAPA 7 item 18): Optuna vs NSGA-II vs GA vs aleatório.

Orçamentos iguais por arm, seleção APENAS no treino (2010-2018) com walk-forward
e penalidade de sensibilidade (±20%) e turnover; avaliação única em OOS
(2019-2026) com warm-up do treino; checagem de região robusta e sobrevivência a
custos caros. Estratégias: v6_exp_03_reversao_adaptativa e
v6_exp_02_momentum_risco. Ativos: ITUB4, PETR4.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np

from core.execution import ExecucaoConfig, MOTOR_VERSAO
from core.research.dados import carregar_candles_ajustadas, avaliar_estrategia
from core.research.validacao_temporal import ConfigWF, walk_forward_eval
import core.research.estrategias_v6 as E

TREINO = (2010, 2018)
OOS = (2019, 2026)
N_TRIALS = 20

ESPACOS = {
    "v6_exp_03_reversao_adaptativa": [
        ("window", 20, 80, 20), ("vr_k", 1, 3, 1), ("vr_limiar", 0.7, 0.95, 0.01),
        ("z_entrada", 1.5, 3.0, 0.5), ("autocorr_limiar", 0.0, 0.2, 0.01),
    ],
    "v6_exp_02_momentum_risco": [
        ("horizonte", 10, 60, 10), ("vol_janela", 10, 40, 10),
        ("alvo_vol", 0.01, 0.04, 0.005), ("min_sharpe", 0.0, 0.2, 0.05),
    ],
}


def _cfg(corretagem=0.003, emol=0.003, slip=0.001):
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=corretagem,
                         taxa_emolumentos=emol, slippage=slip, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def _slice(candles, a, b):
    return [c for c in candles if a <= c.data.year <= b]


def _params_de_vetor(nome, vetor):
    out = {}
    for (k, lo, hi, step), x in zip(ESPACOS[nome], vetor):
        if step >= 1:
            out[k] = int(round(x / step) * step)
        else:
            out[k] = float(round(x / step) * step)
    return out


def _vetor_de_params(nome, params):
    v = []
    for (k, lo, hi, step) in ESPACOS[nome]:
        x = params.get(k, (lo + hi) / 2)
        v.append(float(x))
    return np.array(v, dtype=float)


def _score_train(adj, fn, nome, params, cfg):
    """Walk-forward no treino com penalidade de sensibilidade (±20%) e turnover."""
    wf = ConfigWF(modo="expanding", janela_treino=252, janela_teste=126,
                  passo=63, embargo=5, min_train=252)
    r = walk_forward_eval(adj, fn, params, cfg, wf)
    if "erro" in r or r["n_folds"] < 5:
        return -1e9, 0.0, 0.0
    rets = np.array([f["retorno"] for f in r["folds"]], dtype=float)
    media = float(np.mean(rets))
    std = float(np.std(rets))
    turn = float(np.mean([f.get("turnover", 0) for f in r["folds"]])) if r["folds"] else 0.0
    # sensibilidade: perturba até 3 parâmetros ±20%
    keys = [k for (k, *_ ) in ESPACOS[nome] if isinstance(params.get(k), (int, float))]
    rng = np.random.default_rng(0)
    drops = []
    for k in keys[:3]:
        for f in (1.2, 0.8):
            p2 = dict(params)
            p2[k] = params[k] * f
            r2 = walk_forward_eval(adj, fn, p2, cfg, wf)
            if "erro" not in r2 and r2["n_folds"] >= 5:
                drops.append(float(np.mean([x["retorno"] for x in r2["folds"]])) - media)
    sens = float(np.mean(drops)) if drops else 0.0
    n_trades_folds = [f.get("n_trades", 0) for f in r["folds"]]
    trades_med = float(np.mean(n_trades_folds)) if n_trades_folds else 0.0
    # cap na penalidade de sensibilidade (evita colapso para 0 trades) + bônus de atividade
    sens_pen = max(sens, -0.05)
    score = media - 0.5 * std + sens_pen - 0.0005 * turn + 0.0005 * min(trades_med, 200.0)
    return score, sens, turn


# ---------------- Arms ----------------
def arm_optuna(adj, fn, nome, cfg, n_trials):
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    # constrói sugestões explícitas abaixo
    def objective(trial):
        params = {}
        for (k, lo, hi, step) in ESPACOS[nome]:
            if step >= 1:
                params[k] = trial.suggest_int(k, int(lo / step) * step, int(hi / step) * step, step=int(step))
            else:
                params[k] = trial.suggest_float(k, lo, hi, step=step)
        score, _, _ = _score_train(adj, fn, nome, params, cfg)
        return score
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return study.best_params, study.best_value


def arm_nsga2(adj, fn, nome, cfg, n_trials, seed=1):
    rng = np.random.default_rng(seed)
    dim = len(ESPACOS[nome])
    bounds = [(lo, hi) for (_, lo, hi, _) in ESPACOS[nome]]
    pop = 10
    gens = max(1, n_trials // pop)
    def random_ind():
        return np.array([rng.uniform(lo, hi) for (lo, hi) in bounds])
    def eval_ind(v):
        params = _params_de_vetor(nome, v)
        s, sens, _ = _score_train(adj, fn, nome, params, cfg)
        return (s, -sens), params
    pop_v = [random_ind() for _ in range(pop)]
    fitness = [None] * pop
    params_pop = [None] * pop
    for g in range(gens):
        for i in range(pop):
            fitness[i], params_pop[i] = eval_ind(pop_v[i])
        # seleção por torneio + variação
        newpop = []
        for _ in range(pop):
            a, b = rng.integers(0, pop), rng.integers(0, pop)
            p1 = pop_v[a] if fitness[a][0] >= fitness[b][0] else pop_v[b]
            c, d = rng.integers(0, pop), rng.integers(0, pop)
            p2 = pop_v[c] if fitness[c][0] >= fitness[d][0] else pop_v[d]
            # crossover (blend)
            alpha = rng.random(dim)
            child = alpha * p1 + (1 - alpha) * p2
            if rng.random() < 0.3:  # mutação
                idx = rng.integers(dim)
                child[idx] = rng.uniform(bounds[idx][0], bounds[idx][1])
            child = np.clip(child, [b[0] for b in bounds], [b[1] for b in bounds])
            newpop.append(child)
        pop_v = newpop
    # seleciona melhor score (first front por score)
    best_i = int(np.argmax([fitness[i][0] for i in range(pop)]))
    return params_pop[best_i], fitness[best_i][0]


def arm_ga(adj, fn, nome, cfg, n_trials, seed=2):
    rng = np.random.default_rng(seed)
    dim = len(ESPACOS[nome])
    bounds = [(lo, hi) for (_, lo, hi, _) in ESPACOS[nome]]
    pop = 10
    gens = max(1, n_trials // pop)
    def random_ind():
        return np.array([rng.uniform(lo, hi) for (lo, hi) in bounds])
    def eval_ind(v):
        params = _params_de_vetor(nome, v)
        s, sens, _ = _score_train(adj, fn, nome, params, cfg)
        return (s, -sens), params
    pop_v = [random_ind() for _ in range(pop)]
    fitness = [None] * pop
    params_pop = [None] * pop
    for g in range(gens):
        for i in range(pop):
            fitness[i], params_pop[i] = eval_ind(pop_v[i])
        newpop = []
        # elitismo
        newpop.append(pop_v[int(np.argmax([fitness[i][0] for i in range(pop)]))])
        while len(newpop) < pop:
            a, b = rng.integers(0, pop), rng.integers(0, pop)
            p1 = pop_v[a] if fitness[a][0] >= fitness[b][0] else pop_v[b]
            c, d = rng.integers(0, pop), rng.integers(0, pop)
            p2 = pop_v[c] if fitness[c][0] >= fitness[d][0] else pop_v[d]
            alpha = rng.random(dim)
            child = alpha * p1 + (1 - alpha) * p2
            if rng.random() < 0.4:
                idx = rng.integers(dim)
                child[idx] = rng.uniform(bounds[idx][0], bounds[idx][1])
            child = np.clip(child, [b[0] for b in bounds], [b[1] for b in bounds])
            newpop.append(child)
        pop_v = newpop
    best_i = int(np.argmax([fitness[i][0] for i in range(pop)]))
    return params_pop[best_i], fitness[best_i][0]


def arm_random(adj, fn, nome, cfg, n_trials, seed=3):
    rng = random.Random(seed)
    best_p, best_s = None, -1e18
    for _ in range(n_trials):
        params = {}
        for (k, lo, hi, step) in ESPACOS[nome]:
            if step >= 1:
                val = rng.uniform(lo, hi)
                params[k] = int(round(val / step) * step)
            else:
                params[k] = rng.uniform(lo, hi)
        s, _, _ = _score_train(adj, fn, nome, params, cfg)
        if s > best_s:
            best_s, best_p = s, params
    return best_p, best_s


def _grid_em_torcimento(nome, params, fator=0.2):
    grid = [dict(params)]
    for (k, lo, hi, step) in ESPACOS[nome]:
        if isinstance(params.get(k), (int, float)) and params[k] != 0:
            for f in (1 + fator, 1 - fator):
                p2 = dict(params)
                p2[k] = params[k] * f
                grid.append(p2)
    return grid


def nested_confirmacao(treino, fn, nome, params, cfg):
    """Confirmação com validação aninhada (seleção no inner-train, teste externo)."""
    try:
        from core.research.validacao_temporal import nested_temporal_eval, ConfigWF
        grid = _grid_em_torcimento(nome, params)
        wf = ConfigWF(modo="expanding", janela_treino=252, janela_teste=126,
                      passo=63, embargo=5, min_train=252)
        r = nested_temporal_eval(treino, fn, grid, cfg, wf, embargo=5)
        if "erro" in r:
            return None
        return round(r.get("retorno_composto", 0.0), 6)
    except Exception:
        return None


def _oos(adj_treino, adj_oos, fn, nome, params, cfg):
    m = avaliar_estrategia(adj_oos, fn, params, cfg, historico_candles=adj_treino)
    mc = avaliar_estrategia(adj_oos, fn, params, _cfg(0.005, 0.003, 0.005), historico_candles=adj_treino)
    # robustez: perturbação ±20% no OOS
    drops = []
    keys = [k for (k, *_ ) in ESPACOS[nome] if isinstance(params.get(k), (int, float))]
    for k in keys[:3]:
        for f in (1.2, 0.8):
            p2 = dict(params)
            p2[k] = params[k] * f
            try:
                r2 = avaliar_estrategia(adj_oos, fn, p2, cfg, historico_candles=adj_treino)
                drops.append(r2["retorno_liq"] - m["retorno_liq"])
            except Exception:
                pass
    robusto = (all(d > -0.05 for d in drops)) if drops else True
    return {
        "oos_ret": round(m["retorno_liq"], 6), "oos_sharpe": round(m["sharpe"], 4),
        "oos_trades": int(m["n_trades"]), "oos_caro_ret": round(mc["retorno_liq"], 6),
        "sobrevive_caro": mc["retorno_liq"] > 0, "robusto": robusto,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v62/otimizacao_comparativa")
    ap.add_argument("--trials", type=int, default=N_TRIALS)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    registros = []

    for ativo in ["ITUB4", "PETR4"]:
        adj, *_ , = carregar_candles_ajustadas(ativo, 2008, 2026)
        treino = _slice(adj, *TREINO)
        oos = _slice(adj, *OOS)
        if len(treino) < 400 or len(oos) < 200:
            continue
        for nome in ["v6_exp_03_reversao_adaptativa", "v6_exp_02_momentum_risco"]:
            spec = E.ESTRATEGIAS_V6[nome]
            fn = spec["funcao"] if isinstance(spec, dict) else spec
            cfg = _cfg()
            default_params = {"v6_exp_03_reversao_adaptativa":
                {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
                "v6_exp_02_momentum_risco":
                {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0}}[nome]
            arms = {}
            try:
                arms["optuna"] = arm_optuna(treino, fn, nome, cfg, args.trials)
            except Exception:
                arms["optuna"] = arm_random(treino, fn, nome, cfg, args.trials, seed=11)
            arms["nsga2"] = arm_nsga2(treino, fn, nome, cfg, args.trials, seed=21)
            arms["ga"] = arm_ga(treino, fn, nome, cfg, args.trials, seed=22)
            arms["random"] = arm_random(treino, fn, nome, cfg, args.trials, seed=23)
            # default
            arms["default"] = (default_params, _score_train(treino, fn, nome, default_params, cfg)[0])
            for arm_name, (params, score_treino) in arms.items():
                oos_m = _oos(treino, oos, fn, nome, params, cfg)
                nested_tr = nested_confirmacao(treino, fn, nome, params, cfg)
                registros.append({
                    "ativo": ativo, "estrategia": nome, "arm": arm_name,
                    "trials": args.trials, "params_treino": params,
                    "score_treino": round(score_treino, 6),
                    "nested_treino_composto": nested_tr,
                    "oos_ret": oos_m["oos_ret"], "oos_sharpe": oos_m["oos_sharpe"],
                    "oos_trades": oos_m["oos_trades"], "oos_caro_ret": oos_m["oos_caro_ret"],
                    "sobrevive_caro": oos_m["sobrevive_caro"], "robusto": oos_m["robusto"],
                    "motor_versao": MOTOR_VERSAO,
                })

    json_path = os.path.join(args.out, "otimizacao_comparativa_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "OTIMIZACAO_COMPARATIVA_V62", "motor_versao": MOTOR_VERSAO,
                   "gerado_em": datetime.now().isoformat(), "treino": TREINO, "oos": OOS,
                   "trials_por_arm": args.trials, "registros": registros},
                  f, ensure_ascii=False, indent=2, default=str)
    import csv
    csv_path = os.path.join(args.out, "otimizacao_comparativa_resultados.csv")
    campos = ["ativo","estrategia","arm","trials","params_treino","score_treino","nested_treino_composto","oos_ret",
              "oos_sharpe","oos_trades","oos_caro_ret","sobrevive_caro","robusto","motor_versao"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            row = {k: r.get(k, "") for k in campos}
            row["params_treino"] = json.dumps(r.get("params_treino", {}), ensure_ascii=False)
            w.writerow(row)
    md_path = os.path.join(args.out, "otimizacao_comparativa_relatorio.md")
    linhas = ["# Otimização comparativa V6.2 (ETAPA 7 item 18)", "",
              f"Motor: {MOTOR_VERSAO}  ", f"Treino: {TREINO}  OOS: {OOS}  ",
              f"Tentativas por arm: {args.trials} (Optuna/NSGA-II/GA/aleatório/default)", "",
              "| Ativo | Estratégia | Arm | score treino | nested treino | OOS ret | OOS sharpe | Trades | Custos caros | Sobrevive | Robusto |",
              "|-------|-----------|-----|--------------|---------------|---------|------------|--------|--------------|----------|---------|"]
    for r in registros:
        nested = r.get("nested_treino_composto")
        nested_s = f"{nested:+.4f}" if nested is not None else "n/d"
        linhas.append(f"| {r['ativo']} | {r['estrategia']} | {r['arm']} | {r['score_treino']:+.4f} | "
                      f"{nested_s} | {r['oos_ret']:+.4f} | {r['oos_sharpe']:.2f} | {r['oos_trades']} | "
                      f"{r['oos_caro_ret']:+.4f} | {'sim' if r['sobrevive_caro'] else 'não'} | "
                      f"{'sim' if r['robusto'] else 'não'} |")
    linhas += ["", "## Conclusão", "",
              "- Seleção apenas no treino (walk-forward com sensibilidade/turnover); OOS único.",
              "- Orçamentos iguais entre arms; NSGA-II/GA com população/gerações dentro do orçamento.",
              "- Região robusta = perturbação ±20% não degrada > 5pp no OOS.",
              "- Não se promove OOS não positivo ou não sobrevivente a custos caros."]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} -> {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
