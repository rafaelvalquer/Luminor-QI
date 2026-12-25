"""CAMP-PTS-20ativos-Fast: campanha 20 ativos sem indicadores lentos.

Executa estrategias relevantes nos 20 ativos com MotorExecucao otimizado.
Pula indicadores com computacao O(n*window) em Python puro (ex.: bollinger
com list comprehension de np.std por janela) que causam timeout.
"""
from __future__ import annotations

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series, ATIVOS_20, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal

# Estrategias rapidas (sem indicadores O(n*window) em Python puro)
FAST_STRATEGIES = [
    "sma_cross", "ema_cross", "rsi_strategy", "momentum", "reversao_media",
    "breakout", "donchian_breakout", "turtle_trading", "median_cross",
    "pullback_ema21", "sma_cross_ema200", "sma_cross_adx",
    "hybrid_a", "hybrid_b", "hybrid_c",
    "regime_turtle", "regime_reversao", "regime_adaptativo",
]

# Estrategias lentas (indicadores O(n*window) Python puro) - PULAR
SLOW_STRATEGIES = ["estrategia_bollinger", "adx_strategy", "macd_strategy", "combinada"]

STRATEGY_PARAMS = {
    "sma_cross": {"fast": 20, "slow": 60},
    "ema_cross": {"fast": 12, "slow": 26},
    "rsi_strategy": {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0},
    "momentum": {"window": 20},
    "reversao_media": {"window": 20},
    "breakout": {"window": 20},
    "donchian_breakout": {"window": 20},
    "turtle_trading": {"entry_w": 20, "exit_w": 10},
    "median_cross": {"fast": 9, "slow": 21},
    "pullback_ema21": {},
    "sma_cross_ema200": {"fast": 20, "slow": 60, "ema_w": 200},
    "sma_cross_adx": {"fast": 20, "slow": 60, "adx_w": 14, "adx_lim": 25.0},
    "hybrid_a": {"fast": 9, "slow": 21, "ema200_w": 200, "adx_w": 14, "adx_lim": 25.0},
    "hybrid_b": {"st_w": 10, "st_mult": 3.0, "vol_window": 20, "vol_limiar": 1.0},
    "hybrid_c": {"fast": 9, "slow": 21, "trend_w": 50},
    "regime_turtle": {"entry_w": 20, "exit_w": 10, "adx_w": 14, "adx_trend": 25.0},
    "regime_reversao": {"window": 20, "adx_w": 14, "adx_lateral": 15.0},
    "regime_adaptativo": {"t_entry_w": 20, "t_exit_w": 10, "r_window": 20,
                          "adx_w": 14, "adx_trend": 25.0, "adx_lateral": 15.0},
}


def main():
    series = _carregar_series(ATIVOS_20, 2021, 2026)
    print(f"Series OHLC: {len(series)} ativos", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0003,
        taxa_emolumentos=0.0003,
        slippage=0.001,
        fator_alocacao=0.20,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
    )

    resultados = []
    for nome in FAST_STRATEGIES:
        if nome not in ESTRATEGIAS:
            continue
        params = STRATEGY_PARAMS.get(nome, {})

        sinais = {}
        series_motor = {}
        for ticker, (candles, ohlc) in series.items():
            try:
                sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
                series_motor[ticker] = ohlc
            except Exception as e:
                print(f"  {nome} @ {ticker}: ERRO sinal: {e}", flush=True)
                continue

        if not sinais:
            continue

        def sinal(tkr, ts, preco, _s=sinais):
            return _s[tkr](tkr, ts, preco)

        def gestor(estado, ts, p, a, b, o):
            gestor_stop_alvo(estado, ts, p, a, b, o,
                             stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

        motor = MotorExecucao(cfg)
        t0 = time.time()
        try:
            res = motor.executar(series_motor, sinal,
                                 strategy_id=f"{nome}@20ativos", gestor=gestor)
            t1 = time.time()
            ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
            print(f"  {nome:22s} ret={ret:+7.2%} ordens={len(res.ordens):4d} "
                  f"custos={res.custos_total:>8,.0f} maxdd={res.max_drawdown:6.2f}% "
                  f"recon={res.reconciliado} time={t1-t0:.1f}s", flush=True)
            resultados.append({
                "estrategia": nome,
                "retorno": ret,
                "ordens": len(res.ordens),
                "custos": res.custos_total,
                "maxdd": res.max_drawdown,
                "reconciliado": res.reconciliado,
                "tempo_s": t1 - t0,
                "ativos": len(series),
            })
        except Exception as e:
            print(f"  {nome:22s} ERRO: {e}", flush=True)

    print(f"\nEstrategias lentas puladas: {SLOW_STRATEGIES}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_20ativos_fast.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)


if __name__ == "__main__":
    main()
