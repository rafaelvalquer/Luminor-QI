"""CAMP-PTS-Promissoras: testa estratégias prioritárias com custos corrigidos.

Estratégias: turtle 20/10, turtle 55/10, breakout, donchian 55,
sma_cross, sma_cross_adx, supertrend, median_cross.
Slippages: 0%, 0.01%, 0.03%, 0.05%, 0.10%.
Custos: 0.03%, 0.05%, 0.10%, 0.20%.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series, _default_params, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal

ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

STRATEGIES = [
    ("turtle_trading", {"entry_w": 20, "exit_w": 10}),
    ("turtle_trading", {"entry_w": 55, "exit_w": 10}),
    ("breakout", {"window": 20}),
    ("donchian_breakout", {"window": 55}),
    ("sma_cross", {"fast": 20, "slow": 60}),
    ("sma_cross_adx", {"fast": 20, "slow": 60, "adx_w": 14, "adx_lim": 25.0}),
    ("supertrend", {"window": 10, "mult": 3.0}),
    ("median_cross", {"fast": 20, "slow": 60}),
]

SLIPPAGES = [0.0, 0.0001, 0.0003, 0.0005, 0.001]
CUSTOS = [0.0003, 0.0005, 0.001, 0.002]


def main() -> int:
    series = _carregar_series(ATIVOS_20, 2021, 2026)
    print(f"Series: {len(series)}/{len(ATIVOS_20)} ativos", flush=True)

    resultados = []

    for slip in SLIPPAGES:
        for custo in CUSTOS:
            for nome, params in STRATEGIES:
                if nome not in ESTRATEGIAS:
                    continue

                cfg = ExecucaoConfig(
                    capital_inicial=1_000_000.0,
                    taxa_corretagem=custo / 2,
                    taxa_emolumentos=custo / 2,
                    slippage=slip,
                    fator_alocacao=0.20,
                    stop_pct=0.0,
                    alvo_pct=0.0,
                    desfase_execucao=1,
                )

                sinais = {}
                series_motor = {}
                for ticker, (candles, ohlc) in series.items():
                    try:
                        sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
                        series_motor[ticker] = ohlc
                    except Exception:
                        continue

                if not sinais:
                    continue

                def sinal(ticker, ts, preco, _s=sinais):
                    return _s[ticker](ticker, ts, preco)

                def gestor(estado, ts, p, a, b, o):
                    gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

                motor = MotorExecucao(cfg)
                try:
                    res = motor.executar(series_motor, sinal, strategy_id=f"{nome}@{slip}@{custo}", gestor=gestor)
                    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
                    resultados.append({
                        "slippage": slip, "custo": custo, "estrategia": nome,
                        "params": params, "retorno": ret, "ordens": len(res.ordens),
                        "custos": res.custos_total, "maxdd": res.max_drawdown,
                        "reconciliado": res.reconciliado,
                    })
                    print(f"  slip={slip*100:.2f}% custo={custo*100:.2f}% {nome:18s} "
                          f"ret={ret:+7.2%} ordens={len(res.ordens):4d} maxdd={res.max_drawdown:6.2f}%", flush=True)
                except Exception as exc:
                    print(f"  ERRO {nome} slip={slip} custo={custo}: {exc}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_estrategias_promissoras.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
