"""CAMP-PTS-Optimizacao: grid search focado em parametros de entrada/saida (P4-18).

Testa turtle trading e donchian com janelas de entrada/saida variadas.
Objetivo: reduzir frequencia de negociacao (menos custos) mantendo alpha bruto.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles, serie_ohlc, _construir_sinal
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.strategies.strategies import turtle_trading, donchian_breakout

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]


def _carregar_series(ativos, ini, fim):
    out = {}
    for a in ativos:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        ohlc = serie_ohlc(cs)
        if len(ohlc) >= 150:
            out[a] = (cs, ohlc)
    return out


def run_strategy(func, params, series_motor, sinais, cfg):
    def sinal(ticker, ts, preco):
        return sinais[ticker](ticker, ts, preco)

    def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
               stop=cfg.stop_pct, alvo=cfg.alvo_pct, trailing=0.0):
        from core.execution.gestor_posicao import gestor_stop_alvo
        gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                         stop_pct=stop, alvo_pct=alvo, trailing_pct=trailing)

    motor = MotorExecucao(cfg)
    res = motor.executar(series_motor, sinal, strategy_id="opt", gestor=gestor)
    return res


def main():
    series = _carregar_series(ATIVOS_5, 2021, 2026)
    print(f"Series: {len(series)} ativos")

    # Grid de parametros para turtle: entry_w, exit_w
    turtle_params = [
        (20, 10), (20, 20), (55, 20), (55, 10),
        (10, 5), (30, 15), (40, 20),
    ]
    # Grid para donchian: window
    donchian_params = [10, 20, 40, 55]

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.003,
        taxa_emolumentos=0.003,
        slippage=0.001,
        fator_alocacao=0.20,
        stop_pct=0.0,
        alvo_pct=0.0,  # sem stop/alvo (sem_gestao vence por menos custos)
        desfase_execucao=1,
    )

    resultados = []

    # Turtle grid
    for entry_w, exit_w in turtle_params:
        params = {"entry_w": entry_w, "exit_w": exit_w}
        sinais = {}
        series_motor = {}
        for ticker, (candles, ohlc) in series.items():
            sinais[ticker] = _construir_sinal(turtle_trading, params, candles)
            series_motor[ticker] = ohlc
        res = run_strategy(turtle_trading, params, series_motor, sinais, cfg)
        ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
        print(f"turtle entry={entry_w} exit={exit_w} ret={ret:7.2%} ordens={len(res.ordens):4d} maxdd={res.max_drawdown:6.2f}%")
        resultados.append({"estrategia": "turtle", "entry_w": entry_w, "exit_w": exit_w,
                           "retorno": ret, "ordens": len(res.ordens), "maxdd": res.max_drawdown})

    # Donchian grid
    for window in donchian_params:
        params = {"window": window}
        sinais = {}
        series_motor = {}
        for ticker, (candles, ohlc) in series.items():
            sinais[ticker] = _construir_sinal(donchian_breakout, params, candles)
            series_motor[ticker] = ohlc
        res = run_strategy(donchian_breakout, params, series_motor, sinais, cfg)
        ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
        print(f"donchian w={window} ret={ret:7.2%} ordens={len(res.ordens):4d} maxdd={res.max_drawdown:6.2f}%")
        resultados.append({"estrategia": "donchian", "window": window,
                           "retorno": ret, "ordens": len(res.ordens), "maxdd": res.max_drawdown})

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_optimizacao.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
