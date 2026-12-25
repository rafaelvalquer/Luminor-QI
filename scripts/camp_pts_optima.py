"""CAMP-PTS-Optima: otimiza estratégias promissoras com Optuna.

Estratégias: sma_cross_adx, breakout, turtle_trading, donchian_breakout.
Busca: fast, slow (ou entry_w, exit_w), ADX params.
Otimiza no treino (2021-2024), valida no teste (2025-2026) intocado.
"""
from __future__ import annotations

import json
import os
import sys

import optuna

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.strategies.strategies import ESTRATEGIAS

ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

TREINO = (2021, 2024)
TESTE = (2025, 2026)

E_STRAT = {
    "sma_cross_adx": lambda p: {"fast": p["fast"], "slow": p["slow"], "adx_w": p["adx_w"], "adx_lim": p["adx_lim"]},
    "breakout": lambda p: {"window": p["fast"]},
    "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
    "donchian_breakout": lambda p: {"window": p["fast"]},
}


def _executar(series, nome, params, cfg):
    sinais = {}
    series_motor = {}
    for ticker, (candles, ohlc) in series.items():
        try:
            sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
            series_motor[ticker] = ohlc
        except Exception:
            continue
    if not sinais:
        return None

    def sinal(ticker, ts, preco, _s=sinais):
        return _s[ticker](ticker, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    try:
        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
        return (res.patrimonio_final / cfg.capital_inicial - 1.0), len(res.ordens)
    except Exception:
        return None


def _objective(nome, series, cfg, trial):
    def _s(tx):
        if nome == "sma_cross_adx":
            return {"fast": tx.suggest_int("fast", 10, 50), "slow": tx.suggest_int("slow", 20, 200),
                    "adx_w": 14, "adx_lim": tx.suggest_float("adx_lim", 15.0, 40.0)}
        if nome == "breakout":
            return {"window": tx.suggest_int("fast", 10, 100)}
        if nome == "turtle_trading":
            return {"entry_w": tx.suggest_int("fast", 10, 100), "exit_w": tx.suggest_int("slow", 5, 50)}
        if nome == "donchian_breakout":
            return {"window": tx.suggest_int("fast", 10, 100)}
        return {}

    params = _s(trial)
    r = _executar(series, nome, params, cfg)
    if r is None:
        return -1.0
    return r[0]


def _tune(series, nome, cfg, n_trials=10):
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(lambda t: _objective(nome, series, cfg, t), n_trials=n_trials)
    return study.best_params, study.best_value


def main() -> int:
    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_test = _carregar_series(ATIVOS_5, *TESTE)
    print(f"Treino: {len(series_train)} ativos | Teste: {len(series_test)} ativos", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0, desfase_execucao=1,
    )

    resultados = []
    for nome in ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]:
        if nome not in ESTRATEGIAS:
            continue
        print(f"\n=== {nome} ===", flush=True)
        try:
            best_params, best_train = _tune(series_train, nome, cfg, n_trials=15)
            print(f"  Melhor treino: {best_train:+.2%} params={best_params}", flush=True)
            # Validar no teste intocado
            r = _executar(series_test, nome, best_params, cfg)
            if r is not None:
                print(f"  Teste: {r[0]:+.2%} ordens={r[1]}", flush=True)
            else:
                print(f"  Teste: sem resultados", flush=True)
            resultados.append({
                "estrategia": nome, "best_params": best_params,
                "treino": best_train, "teste": r[0] if r is not None else None,
                "ordens_teste": r[1] if r is not None else 0,
            })
        except Exception as exc:
            print(f"  ERRO: {exc}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_optima.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
