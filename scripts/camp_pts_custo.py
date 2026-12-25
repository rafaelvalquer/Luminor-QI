"""CAMP-PTS-Custo: sensibilidade aos custos (P2-11).

Testa as melhores estrategias em diferentes niveis de custo:
0%, 0.03%, 0.05%, 0.10%, 0.20%, 0.40%.

Identifica o ponto de equilibrio de cada estrategia.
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
from core.research.dados import _construir_sinal, serie_ohlc

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

CUSTOS = [0.0, 0.003, 0.005, 0.010, 0.020, 0.040]  # 0%, 0.03%, 0.05%, 0.10%, 0.20%, 0.40%

MELHORES = ["breakout", "adx", "sma_cross_adx", "turtle_trading", "donchian_breakout"]


def main():
    series = _carregar_series(ATIVOS_5, 2021, 2026)
    print(f"Series: {len(series)} ativos")

    resultados = []
    for custo in CUSTOS:
        for nome in MELHORES:
            params = _default_params(nome)
            cfg = ExecucaoConfig(
                capital_inicial=1_000_000.0,
                taxa_corretagem=custo / 2,
                taxa_emolumentos=custo / 2,
                slippage=0.001,
                fator_alocacao=0.20,
                stop_pct=0.05,
                alvo_pct=0.10,
                desfase_execucao=1,
            )
            sinais = {}
            series_motor = {}
            for ticker, (candles, ohlc) in series.items():
                sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
                series_motor[ticker] = ohlc

            def sinal(ticker, ts, preco):
                return sinais[ticker](ticker, ts, preco)

            motor = MotorExecucao(cfg)
            def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                       stop=0.05, alvo=0.10, trailing=0.0):
                gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                                 stop_pct=stop, alvo_pct=alvo, trailing_pct=trailing)

            res = motor.executar(series_motor, sinal, strategy_id=f"{nome}@{custo:.3f}", gestor=gestor)
            ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
            print(f"custo={custo:.1%} {nome:22s} ret={ret:.2%} ordens={len(res.ordens)} "
                  f"custos={res.custos_total:,.0f} maxdd={res.max_drawdown:.2f}%")
            resultados.append({
                "custo": custo,
                "estrategia": nome,
                "retorno": ret,
                "ordens": len(res.ordens),
                "custos": res.custos_total,
                "maxdd": res.max_drawdown,
            })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_custo_sensibilidade.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
