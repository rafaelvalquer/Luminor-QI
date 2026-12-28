"""Otimização após validação (V6.2 ETAPA 7 item 18), com penalidade de sensibilidade.

Compara Optuna (TPE) vs busca aleatória com orçamentos iguais, selecionando em
período de TREINO e avaliando UMA vez em OOS (2019-2026). Penaliza sensibilidade
(perturbação ±20% dos parâmetros) e turnover. Não herda fitness de estratégias
anteriores. Usa dados ajustados e motor corrigido.

Estratégias: v6_exp_03_reversao_adaptativa e v6_exp_02_momentum_risco.
Ativos: ITUB4, PETR4. Treino 2010-2018; OOS 2019-2026.
"""
from __future__ import annotations

import argparse
import csv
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
N_TRIALS = 60


def _cfg(corretagem=0.003, emol=0.003, slip=0.001):
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=corretagem,
                         taxa_emolumentos=emol, slippage=slip, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def _slice(candles, a, b):
    return [c for c in candles if a <= c.data.year <= b]


def _objeto_walkforward(adj, fn, params, cfg, min_train=252, janela=126, passo=63):
    wf = ConfigWF(modo="expanding", janela_treino=252, janela_teste=janela,
                  passo=passo, embargo=5, min_train=min_train)
    r = walk_forward_eval(adj, fn, params, cfg, wf)
    if "erro" in r or r["n_folds"] < 5:
        return -1e9, r
    rets = np.array([f["retorno"] for f in r["folds"]], dtype=float)
    media = float(np.mean(rets))
    std = float(np.std(rets))
    # penalidade de sensibilidade: perturba params ±20% e reavalia média
    drops = []
    base = media
    for k in params:
        if isinstance(params[k], (int, float)) and params[k] != 0:
            for f in (1.2, 0.8):
                p2 = dict(params)
                p2[k] = params[k] * f
                try:
                    r2 = walk_forward_eval(adj, fn, p2, cfg, wf)
                    if "erro" not in r2 and r2["n_folds"] >= 5:
                        drops.append(float(np.mean([x["retorno"] for x in r2["folds"]])) - base)
                except Exception:
                    pass
    sens = float(np.mean(drops)) if drops else 0.0
    # turnover médio das folds
    turn = float(np.mean([f.get("turnover", 0) for f in r["folds"]])) if r["folds"] else 0.0
    score = media - 0.5 * std + sens - 0.0005 * turn
    return score, r


def _random_params(nome, rng):
    if nome == "v6_exp_03_reversao_adaptativa":
        return {"window": int(rng.choice([20, 40, 60, 80])),
                "vr_k": int(rng.choice([1, 2, 3])),
                "vr_limiar": float(rng.choice([0.7, 0.8, 0.9, 0.95])),
                "z_entrada": float(rng.choice([1.5, 2.0, 2.5, 3.0])),
                "autocorr_limiar": float(rng.choice([0.0, 0.05, 0.1, 0.2]))}
    if nome == "v6_exp_02_momentum_risco":
        return {"horizonte": int(rng.choice([10, 20, 40, 60])),
                "vol_janela": int(rng.choice([10, 20, 40])),
                "alvo_vol": float(rng.choice([0.01, 0.02, 0.03, 0.04])),
                "min_sharpe": float(rng.choice([0.0, 0.1, 0.2]))}
    return {}


def otimizar_optuna(adj, fn, nome, cfg, n_trials=N_TRIALS):
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial):
        if nome == "v6_exp_03_reversao_adaptativa":
            params = {
                "window": trial.suggest_int("window", 20, 80, step=20),
                "vr_k": trial.suggest_int("vr_k", 1, 3),
                "vr_limiar": trial.suggest_float("vr_limiar", 0.7, 0.95),
                "z_entrada": trial.suggest_float("z_entrada", 1.5, 3.0, step=0.5),
                "autocorr_limiar": trial.suggest_float("autocorr_limiar", 0.0, 0.2),
            }
        else:
            params = {
                "horizonte": trial.suggest_int("horizonte", 10, 60, step=10),
                "vol_janela": trial.suggest_int("vol_janela", 10, 40, step=10),
                "alvo_vol": trial.suggest_float("alvo_vol", 0.01, 0.04),
                "min_sharpe": trial.suggest_float("min_sharpe", 0.0, 0.2),
            }
        score, _ = _objeto_walkforward(adj, fn, params, cfg)
        return score

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return study.best_params, study.best_value


def otimizar_random(adj, fn, nome, cfg, n_trials=N_TRIALS, seed=7):
    rng = random.Random(seed)
    best_p, best_s = None, -1e18
    for _ in range(n_trials):
        params = _random_params(nome, rng)
        score, _ = _objeto_walkforward(adj, fn, params, cfg)
        if score > best_s:
            best_s, best_p = score, params
    return best_p, best_s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v62/otimizacao")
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
            # defaults
            default_params = {"v6_exp_03_reversao_adaptativa":
                {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
                "v6_exp_02_momentum_risco":
                {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0}}[nome]
            # Optuna
            try:
                best_p, best_s = otimizar_optuna(treino, fn, nome, cfg, args.trials)
                arm = "optuna"
            except Exception:
                best_p, best_s = otimizar_random(treino, fn, nome, cfg, args.trials)
                arm = "random_fallback"
            # controle aleatório (mesmo orçamento)
            ctrl_p, ctrl_s = otimizar_random(treino, fn, nome, cfg, args.trials, seed=123)
            # avaliação OOS direta (holdout 2019-2026 com warm-up do treino)
            def avalia_directo(params):
                m = avaliar_estrategia(oos, fn, params, cfg, historico_candles=treino)
                mc = avaliar_estrategia(oos, fn, params, _cfg(0.005, 0.003, 0.005), historico_candles=treino)
                return m, mc

            m_def, mc_def = avalia_directo(default_params)
            m_best, mc_best = avalia_directo(best_p)
            m_ctrl, mc_ctrl = avalia_directo(ctrl_p)
            registros.append({
                "ativo": ativo, "estrategia": nome, "arm": arm,
                "trials": args.trials,
                "params_treino": best_p,
                "score_treino": round(best_s, 6),
                "params_controle": ctrl_p,
                "score_controle": round(ctrl_s, 6),
                "oos_default_ret": round(m_def["retorno_liq"], 6),
                "oos_best_ret": round(m_best["retorno_liq"], 6),
                "oos_ctrl_ret": round(m_ctrl["retorno_liq"], 6),
                "oos_best_sharpe": round(m_best["sharpe"], 4),
                "oos_best_n_trades": int(m_best["n_trades"]),
                "oos_best_caro_ret": round(mc_best["retorno_liq"], 6),
                "oos_best_caro_sobrevive": mc_best["retorno_liq"] > 0,
                "motor_versao": MOTOR_VERSAO,
            })

    json_path = os.path.join(args.out, "otimizacao_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "OTIMIZACAO_V62", "motor_versao": MOTOR_VERSAO,
                   "gerado_em": datetime.now().isoformat(), "treino": TREINO, "oos": OOS,
                   "trials": args.trials, "registros": registros},
                  f, ensure_ascii=False, indent=2, default=str)
    md_path = os.path.join(args.out, "otimizacao_relatorio.md")
    csv_path = os.path.join(args.out, "otimizacao_resultados.csv")
    campos = ["ativo","estrategia","arm","trials","params_treino","score_treino","params_controle",
              "score_controle","oos_default_ret","oos_best_ret","oos_ctrl_ret","oos_best_sharpe",
              "oos_best_n_trades","oos_best_caro_ret","oos_best_caro_sobrevive","motor_versao"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            row = {k: r.get(k, "") for k in campos}
            row["params_treino"] = json.dumps(r.get("params_treino", {}), ensure_ascii=False)
            row["params_controle"] = json.dumps(r.get("params_controle", {}), ensure_ascii=False)
            w.writerow(row)
    linhas = ["# Otimização após validação (V6.2 ETAPA 7 item 18)", "",
              f"Motor: {MOTOR_VERSAO}  ", f"Treino: {TREINO}  OOS: {OOS}  ",
              f"Tentativas por arm: {args.trials} (Optuna TPE vs aleatório, orçamentos iguais)", "",
              "| Ativo | Estratégia | Arm | Params treino | OOS default | OOS melhor | OOS controle | OOS melhor sharpe | Trades | Custos caros | Sobrevive |",
              "|-------|-----------|-----|---------------|-------------|------------|--------------|-------------------|--------|--------------|----------|"]
    for r in registros:
        linhas.append(f"| {r['ativo']} | {r['estrategia']} | {r['arm']} | `{json.dumps(r['params_treino'], ensure_ascii=False)}` | "
                      f"{r['oos_default_ret']:+.4f} | {r['oos_best_ret']:+.4f} | {r['oos_ctrl_ret']:+.4f} | "
                      f"{r['oos_best_sharpe']:.2f} | {r['oos_best_n_trades']} | {r['oos_best_caro_ret']:+.4f} | "
                      f"{'sim' if r['oos_best_caro_sobrevive'] else 'não'} |")
    linhas += ["", "## Conclusão", "",
              "- Seleção apenas no treino; OOS avaliado uma única vez por configuração.",
              "- Penalidade de sensibilidade (±20%) e turnover no objetivo de treino.",
              "- Orçamentos iguais Optuna vs aleatório; sem herança de fitness.",
              "- Não se promove estratégia com OOS não positivo ou não sobrevivente a custos caros."]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} -> {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
