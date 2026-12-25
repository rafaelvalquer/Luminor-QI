"""CAMP-PTS-NSGA2: otimizacao multiobjetivo (NSGA-II) no treino.

Objetivos (todos maximizados pelo otimizador):
1. excesso_cdi_treino      : retorno treino - CDI anualizado
2. sharpe_treino           : Sharpe anualizado da curva de patrimonio
3. neg_maxdd_treino        : -max drawdown
4. neg_custo_treino        : -drag de custos (custos / capital inicial)
5. neg_turnover_treino     : -turnover (nome/valor negociado / capital)
6. neg_pior_subperiodo     : -min(retorno 2021-2022, retorno 2023-2024)

O teste final (2025-2026) NAO entra na selecao: e avaliado depois apenas para
reportar a frente de Pareto out-of-sample. Nao reutiliza o teste para escolher
parametros nem para remover pontos da frente.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import optuna

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series
from scripts.camp_pts_optima import (ATIVOS_5, E_STRAT, TREINO, TESTE, _validar_params,
                                    _preparar)
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.macro.cdi import cdi_diario_decimal

ESTRATEGIAS_LISTA = ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]
OBJETIVOS = ["excesso_cdi_treino", "sharpe_treino", "neg_maxdd_treino",
             "neg_custo_treino", "neg_turnover_treino", "neg_pior_subperiodo"]


def _cdi_total(ini, fim):
    try:
        s = cdi_diario_decimal(ini, fim)
        if len(s) == 0:
            return 0.0
        return float((1.0 + float(s.mean())) ** 252 - 1.0)
    except Exception:
        return 0.0


def _sharpe(serie):
    if serie is None or len(serie) < 3:
        return 0.0
    rets = []
    for a, b in zip(serie, serie[1:]):
        if a > 0:
            rets.append(b / a - 1.0)
    if len(rets) < 3:
        return 0.0
    media = sum(rets) / len(rets)
    var = sum((r - media) ** 2 for r in rets) / (len(rets) - 1)
    if var <= 0:
        return 0.0
    import math
    return float(media / math.sqrt(var) * math.sqrt(252))


def _executar_full(series, nome, params_opt, cfg):
    """Como _executar, mas devolve metrics do sol (serie, custos, turnover)."""
    params_strat = E_STRAT[nome](params_opt)
    ok, motivo = _validar_params(nome, params_strat)
    if not ok:
        return {"status": "invalidos", "detalhe": motivo, "retorno": None,
                "ordens": 0, "sol": None}
    sinais, series_motor, erro = _preparar(series, nome, params_strat)
    if erro:
        return {"status": "falha", "detalhe": erro, "retorno": None,
                "ordens": 0, "sol": None}

    def sinal(ticker, ts, preco, _s=sinais):
        return _s[ticker](ticker, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0,
                         trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    try:
        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
    except Exception as exc:
        return {"status": "falha", "detalhe": f"execucao: {exc}", "retorno": None,
                "ordens": 0, "sol": None}
    n_ordens = len(res.ordens)
    if n_ordens == 0:
        return {"status": "zero_ops", "detalhe": "sem operacoes no periodo",
                "retorno": 0.0, "ordens": 0, "sol": res}
    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    return {"status": "ok", "detalhe": "", "retorno": ret, "ordens": n_ordens,
            "sol": res, "params_strat": params_strat}


def _objeto(nome, series, series_halves, cfg, cdi_tr):
    def objective(trial):
        if nome == "sma_cross_adx":
            fast = trial.suggest_int("fast", 10, 50)
            slow = trial.suggest_int("slow", 20, 200)
            if fast >= slow:
                return [-1e3] * 6
            params = {"fast": fast, "slow": slow, "adx_w": 14,
                      "adx_lim": trial.suggest_float("adx_lim", 15.0, 40.0)}
        elif nome == "breakout":
            params = {"fast": trial.suggest_int("fast", 10, 100)}
        elif nome == "turtle_trading":
            fast = trial.suggest_int("fast", 10, 100)
            slow = trial.suggest_int("slow", 5, 50)
            if fast >= slow:
                return [-1e3] * 6
            params = {"fast": fast, "slow": slow}
        elif nome == "donchian_breakout":
            params = {"fast": trial.suggest_int("fast", 10, 100)}
        else:
            return [-1e3] * 6

        r = _executar_full(series, nome, params, cfg)
        if r["status"] != "ok":
            return [-1e3] * 6
        sol = r["sol"]
        ret = r["retorno"]

        sharpe = _sharpe(getattr(sol, "patrimonio_serie", None))
        custo = float(getattr(sol, "custos_total", 0.0)) / cfg.capital_inicial
        turn = float(getattr(sol, "turnover", 0.0))
        maxdd = float(getattr(sol, "max_drawdown", 0.0)) / 100.0

        pior = ret
        for sh in series_halves:
            rh = _executar_full(sh, nome, params, cfg)
            if rh["status"] != "ok":
                pior = -1e3
                break
            pior = min(pior, rh["retorno"])

        return [
            ret - cdi_tr,
            sharpe,
            -maxdd,
            -custo,
            -turn,
            -pior,
        ]

    return objective


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=80)
    ap.add_argument("--out", default="reports/research/PTS/pts_nsga2.json")
    ap.add_argument("--strategies", default=",".join(ESTRATEGIAS_LISTA))
    args = ap.parse_args()

    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_h1 = _carregar_series(ATIVOS_5, 2021, 2022)
    series_h2 = _carregar_series(ATIVOS_5, 2023, 2024)
    print(f"Treino: {len(series_train)} ativos | half1: {len(series_h1)} | half2: {len(series_h2)}",
          flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
        desfase_execucao=1, taxa_cdi_diaria=None,
    )
    cdi_tr = _cdi_total(*TREINO)
    print(f"CDI treino anualizado: {cdi_tr:.4%}", flush=True)

    series_halves = [series_h1, series_h2]
    nomes = [s for s in args.strategies.split(",") if s in E_STRAT]
    resultados = []

    for nome in nomes:
        print(f"\n=== {nome} ({args.trials} trials) ===", flush=True)
        study = optuna.create_study(
            directions=["maximize"] * 6,
            sampler=optuna.samplers.NSGAIISampler(seed=42, population_size=40),
        )
        study.optimize(_objeto(nome, series_train, series_halves, cfg, cdi_tr),
                       n_trials=args.trials)
        front = study.best_trials
        print(f"  frente de Pareto: {len(front)} solicoes", flush=True)
        for i, t in enumerate(front):
            vals = list(t.values)
            print(f"  [{i:02d}] excesso={vals[0]:+.2%} sharpe={vals[1]:.2f} "
                  f"dd={-vals[2]:.2%} custo={-vals[3]:.4%} "
                  f"turn={-vals[4]:.2%} pior={-vals[5]:+.2%} params={t.params}",
                  flush=True)
        resultados.append({
            "estrategia": nome,
            "trials": args.trials,
            "cdi_treino_anualizado": cdi_tr,
            "objetivos": OBJETIVOS,
            "frente_pareto": [
                {"params": t.params, "objetivos": dict(zip(OBJETIVOS, t.values)),
                 "numero_trials": t.number}
                for t in front
            ],
        })

    out = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
