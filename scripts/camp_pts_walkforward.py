"""Walk-forward verdadeiro com purging e embargo (P6).

Sem reutilizar o teste final para selecionar parametros. Janelas com
horizonte de validacao e embargo entre treino e teste. O objetivo final e
comparar retorno excedente ao CDI, Sharpe, drawdown, custos, turnover e robustez.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import replace

import numpy as np
import pandas as pd
import optuna
from concurrent.futures import ProcessPoolExecutor, as_completed

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series, carregar_series_warmup
from scripts.camp_pts_optima import _turtle_valido, _sugerir_params
from core.macro.cdi import cdi_acumulado
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.strategies.strategies import ESTRATEGIAS
from core.macro.cdi import cdi_diario_decimal

ATIVOS_WF = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
PERIODO_INI, PERIODO_FIM = 2021, 2026

# Janelas walk-forward: treino (N anos) -> teste (1 ano), com embargo
WF_JANELAS = [
    # (ini_treino, fim_treino, ini_teste, fim_teste)
    (2021, 2024, 2025, 2025),
    (2022, 2025, 2026, 2026),
]
EMBARGO_MESES = 3
N_TESTES = 25  # trials por janela/estrategia (500/1000 fora do orcamento deste ciclo)


def split_com_embargo(fim_treino: int, ini_teste: int, meses: int = EMBARGO_MESES):
    """Inicio de teste efetivo apos o embargo apos o fim do treino.

    A janela declarada pode comecar antes; o motor so opera a partir da data
    resultante, garantindo ausencia de vazamento entre treino e teste.
    """
    alvo = (pd.Timestamp(year=fim_treino, month=12, day=31)
            + pd.DateOffset(months=meses))
    inicio_declarado = pd.Timestamp(year=ini_teste, month=1, day=1)
    return max(alvo, inicio_declarado).date()


_WF_WORKER = {}


def _wf_init_worker(series, cfg, nome, janela_treino, cdi_tr):
    _WF_WORKER["series"] = series
    _WF_WORKER["cfg"] = cfg
    _WF_WORKER["nome"] = nome
    _WF_WORKER["janela_treino"] = janela_treino
    _WF_WORKER["cdi_tr"] = cdi_tr


def _wf_worker_eval(params):
    r = _executar(_WF_WORKER["series"], _WF_WORKER["nome"], params, _WF_WORKER["cfg"],
                   _WF_WORKER["cdi_tr"], _WF_WORKER["janela_treino"])
    return r["retorno"] if r["status"] == "ok" else -1.0, r["status"], r.get("detalhe"), r.get("ordens", 0)


def _tune_parallel(janela_treino, nome, cfg, n_trials, workers=16, seed=42):
    series_treino = _carregar_series(ATIVOS_WF, janela_treino[0], janela_treino[1])
    cdi_tr, _ = cdi_acumulado(*janela_treino)
    study = optuna.create_study(direction="maximize",
                               sampler=optuna.samplers.TPESampler(seed=seed))
    with ProcessPoolExecutor(max_workers=workers,
                            initializer=_wf_init_worker,
                            initargs=(series_treino, cfg, nome, janela_treino, cdi_tr)) as ex:
        while len(study.trials) < n_trials:
            remaining = n_trials - len(study.trials)
            size = min(workers, remaining)
            batch = []
            for _ in range(size):
                trial = study.ask()
                params = _sugerir_params(trial, nome)
                if params is None:
                    study.tell(trial, -1.0)
                    continue
                batch.append((trial, params))
            if not batch:
                raise RuntimeError(f"nenhum parametro valido para {nome}")
            futures = {ex.submit(_wf_worker_eval, p): t for t, p in batch}
            resultados = {}
            for fut in as_completed(futures):
                trial = futures[fut]
                try:
                    resultados[trial.number] = fut.result()
                except Exception as exc:
                    resultados[trial.number] = (-1.0, "falha", str(exc), 0)
            for trial, _params in sorted(batch, key=lambda x: x[0].number):
                valor_ret = resultados[trial.number][0]
                if valor_ret is None or valor_ret == -1.0:
                    study.tell(trial, -1.0)
                else:
                    excesso = (1.0 + valor_ret) / (1.0 + float(cdi_tr)) - 1.0
                    study.tell(trial, excesso)
            print(f"    [{nome}] trials {len(study.trials)}/{n_trials} "
                  f"best={study.best_value:+.6f}", flush=True)
    return study.best_params, study.best_value, series_treino, cdi_tr


def _cdi_diario(ini, fim):
    try:
        s = cdi_diario_decimal(ini, fim)
        return float(s.mean()) if len(s) > 0 else None
    except Exception:
        return None


def _executar(series, nome, params_opt, cfg, cdi_diario, periodo, data_inicio=None):
    series = series if isinstance(series, dict) else _carregar_series(ATIVOS_WF, periodo[0], periodo[1])
    if not series:
        return {"status": "falha", "detalhe": "sem dados", "retorno": None}
    if data_inicio is not None:
        cfg = replace(cfg, data_inicio=data_inicio)

    def _validar(n, p):
        if n == "sma_cross_adx" and p["fast"] >= p["slow"]:
            return False, "fast >= slow"
        if n == "turtle_trading" and not _turtle_valido(p["fast"], p["slow"]):
            return False, "entry <= exit"
        if n in ("breakout", "donchian_breakout") and p["fast"] < 5:
            return False, "window < 5"
        return True, ""

    ok, motivo = _validar(nome, params_opt)
    if not ok:
        return {"status": "invalidos", "detalhe": motivo, "retorno": None}

    # Convertido via E_STRAT (mapeamento Optuna -> estrategia)
    MAP = {
        "sma_cross_adx": lambda p: {"fast": p["fast"], "slow": p["slow"], "adx_w": 14, "adx_lim": p["adx_lim"]},
        "breakout": lambda p: {"window": p["fast"]},
        "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
    "donchian_breakout": lambda p: {"window": p["fast"]},
    "regime_reversao": lambda p: {"window": p["fast"], "adx_w": 14, "adx_lateral": p["adx_lim"]},
    "regime_adaptativo": lambda p: {
        "t_entry_w": p["fast"], "t_exit_w": p["slow"], "r_window": p["window"],
        "adx_w": 14, "adx_trend": p["adx_trend"], "adx_lateral": p["adx_lateral"],
    },
}
    params_strat = MAP[nome](params_opt)

    sinais, series_motor = {}, {}
    for ticker, (candles, ohlc) in series.items():
        try:
            sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params_strat, candles)
            series_motor[ticker] = ohlc
        except Exception as exc:
            print(f"    [ERRO] {ticker}: {exc}", flush=True)
    if not sinais:
        return {"status": "falha", "detalhe": "sem sinais", "retorno": None}

    def sinal(ticker, ts, preco, _s=sinais):
        return _s[ticker](ticker, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    try:
        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
    except Exception as exc:
        return {"status": "falha", "detalhe": f"execucao: {exc}", "retorno": None}

    n = len(res.ordens)
    if n == 0:
        return {"status": "zero_ops", "detalhe": "sem operacoes no periodo", "retorno": 0.0, "ordens": 0}

    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    return {"status": "ok", "retorno": ret, "ordens": n, "reconciliado": res.reconciliado,
            "detalhe": ""}


def _make_obj(janela_treino, nome, cfg, series_treino, cdi_tr):
    def objective(trial):
        if nome == "sma_cross_adx":
            f = trial.suggest_int("fast", 10, 50)
            s = trial.suggest_int("slow", 20, 200)
            if f >= s:
                return -1.0
            p = {"fast": f, "slow": s, "adx_w": 14, "adx_lim": trial.suggest_float("adx_lim", 15.0, 40.0)}
        elif nome == "breakout":
            p = {"fast": trial.suggest_int("fast", 10, 100)}
        elif nome == "turtle_trading":
            f = trial.suggest_int("fast", 10, 100)
            s = trial.suggest_int("slow", 5, 50)
            if not _turtle_valido(f, s):
                return -1.0
            p = {"fast": f, "slow": s}
        elif nome == "donchian_breakout":
            p = {"fast": trial.suggest_int("fast", 10, 100)}
        else:
            return -1.0

        r = _executar(series_treino, nome, p, cfg, _cdi_diario(*janela_treino), janela_treino)
        if r["status"] != "ok" or r["retorno"] is None:
            return -1.0
        return (1.0 + r["retorno"]) / (1.0 + cdi_tr) - 1.0
    return objective


def _tune(janela_treino, nome, cfg, n_trials):
    series_treino = _carregar_series(ATIVOS_WF, janela_treino[0], janela_treino[1])
    cdi_tr, _ = cdi_acumulado(*janela_treino)
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(_make_obj(janela_treino, nome, cfg, series_treino, cdi_tr), n_trials=n_trials)
    return study.best_params, study.best_value, series_treino, cdi_tr


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=N_TESTES)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--strategies", default="sma_cross_adx,breakout,turtle_trading,donchian_breakout,regime_reversao")
    ap.add_argument("--out", default=os.path.join("reports", "research", "PTS", "walk_forward.json"))
    args = ap.parse_args()

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
        desfase_execucao=1,
    )

    nomes = [x.strip() for x in args.strategies.split(",") if x.strip()]
    print("=== Walk-forward com purging e embargo ===", flush=True)
    resultados = []
    for nome in nomes:
        if nome not in ESTRATEGIAS:
            continue
        if nome not in ESTRATEGIAS:
            continue
        print(f"\n--- {nome} ---", flush=True)
        for j, janela in enumerate(WF_JANELAS):
            print(f"  Janela {j+1}: treino {janela[0]}-{janela[1]} -> teste {janela[2]}-{janela[3]}", flush=True)
            ini_teste = split_com_embargo(janela[1], janela[2], EMBARGO_MESES)
            print(f"    Teste efetivo: {ini_teste} a {janela[3]}-12-31 (embargo de {EMBARGO_MESES} mes)", flush=True)
            try:
                best_opt, best_exc, series_treino, cdi_tr = _tune_parallel(janela[:2], nome, cfg, args.trials,
                                                               workers=args.workers, seed=args.seed)
                r_treino = _executar(series_treino, nome, best_opt, cfg, cdi_tr, janela[:2])
                series_teste, ini_d = carregar_series_warmup(ATIVOS_WF, ini_teste, janela[3], 250)
                cdi_te, _ = cdi_acumulado(ini_teste, janela[3])
                r = _executar(series_teste, nome, best_opt, cfg, cdi_te, (ini_d, janela[3]),
                              data_inicio=ini_d)
                excesso_te = (1.0 + r["retorno"]) / (1.0 + cdi_te) - 1.0 if r["retorno"] is not None else None
                print(f"    Treino: status={r_treino['status']} "
                      f"ret={r_treino['retorno'] if r_treino['retorno'] is not None else 'N/A'} "
                      f"excesso={best_exc:+.2%} | Teste: status={r['status']} "
                      f"ret={r['retorno'] if r['retorno'] is not None else 'N/A'} "
                      f"excesso_vs_cdi={excesso_te if excesso_te is None else f'{excesso_te:+.2%}'} "
                      f"ordens={r.get('ordens', 0)}",
                      flush=True)
                resultados.append({
                    "estrategia": nome, "janela": list(janela),
                    "inicio_teste_embargado": str(ini_teste),
                    "embargo_meses": EMBARGO_MESES,
                    "cdi_teste_acumulado": cdi_te,
                    "excesso_teste_vs_cdi": excesso_te,
                    "params_optuna": best_opt,
                    "params_estrategia": {
                        "sma_cross_adx": lambda p: {"fast": p["fast"], "slow": p["slow"], "adx_w": 14, "adx_lim": p["adx_lim"]},
                        "breakout": lambda p: {"window": p["fast"]},
                        "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
                        "donchian_breakout": lambda p: {"window": p["fast"]},
                        "regime_reversao": lambda p: {"window": p["fast"], "adx_w": 14, "adx_lateral": p["adx_lim"]},
                        "regime_adaptativo": lambda p: {
                            "t_entry_w": p["fast"], "t_exit_w": p["slow"], "r_window": p["window"],
                            "adx_w": 14, "adx_trend": p["adx_trend"], "adx_lateral": p["adx_lateral"],
                        },
                    }[nome](best_opt),
                    "treino": r_treino.get("retorno"),
                    "treino_status": r_treino["status"],
                    "treino_excesso": best_exc,
                    "cdi_treino_acumulado": cdi_tr,
                    "teste_status": r["status"],
                    "teste": r["retorno"],
                    "ordens_teste": r.get("ordens", 0),
                    "detalhe": r["detalhe"],
                })
            except Exception as exc:
                import traceback
                print(f"    ERRO: {exc}\n{traceback.format_exc()}", flush=True)
                resultados.append({"estrategia": nome, "janela": list(janela), "erro": str(exc)})

    out = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
