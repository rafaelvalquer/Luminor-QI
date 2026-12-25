"""CAMP-PTS-PorAcao: resultados individuais por ativo (desagregados).

Executa cada estrategia separadamente por ativo (carteira unica) e reporta
retorno, ordens, custos e maxdd por ticker. Isso evita mascarar
underperformance de ativos específicos em resultados agregados.

Estrategias: regime_turtle, regime_reversao, regime_adaptativo, turtle_trading, reversao_media.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

STRATEGIES = [
    ("regime_turtle", {"entry_w": 20, "exit_w": 10, "adx_w": 14, "adx_trend": 25.0}),
    ("regime_reversao", {"window": 20, "adx_w": 14, "adx_lateral": 15.0}),
    ("regime_adaptativo", {"t_entry_w": 20, "t_exit_w": 10, "r_window": 20,
                           "adx_w": 14, "adx_trend": 25.0, "adx_lateral": 15.0}),
    ("turtle_trading", {"entry_w": 20, "exit_w": 10}),
    ("reversao_media", {"window": 20}),
]

PERIODOS = [
    (2021, 2026, "principal"),
    (2008, 2009, "crise_2008"),
    (2020, 2020, "pandemia_2020"),
]


def main():
    resultados = []
    for ini, fim, label in PERIODOS:
        series = _carregar_series(ATIVOS_5, ini, fim)
        print(f"\n=== {label} ({ini}-{fim}): {len(series)} ativos ===")

        for ticker in sorted(series.keys()):
            candles, ohlc = series[ticker]
            # Carregar sinais para este ativo apenas
            for nome, params in STRATEGIES:
                if nome not in ESTRATEGIAS:
                    continue
                cfg = ExecucaoConfig(
                    capital_inicial=1_000_000.0,
                    taxa_corretagem=0.0003,
                    taxa_emolumentos=0.0003,
                    slippage=0.001,
                    fator_alocacao=1.0,  # 100% alocado neste ativo
                    stop_pct=0.0,
                    alvo_pct=0.0,
                    desfase_execucao=1,
                )
                sinais = {ticker: _construir_sinal(ESTRATEGIAS[nome], params, candles)}
                series_motor = {ticker: ohlc}

                def sinal(tkr, ts, preco, _s=sinais[ticker]):
                    return _s(tkr, ts, preco)

                def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts):
                    gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts,
                                     aberturas_ts, stop_pct=0.0, alvo_pct=0.0,
                                     trailing_pct=0.0)

                motor = MotorExecucao(cfg)
                res = motor.executar(series_motor, sinal,
                                     strategy_id=f"{nome}@{ticker}@{label}", gestor=gestor)
                ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
                print(f"  {ticker:6s} {nome:22s} ret={ret:7.2%} ordens={len(res.ordens):4d} "
                      f"custos={res.custos_total:>8,.0f} maxdd={res.max_drawdown:6.2f}% "
                      f"recon={res.reconciliado}")
                resultados.append({
                    "periodo": label, "ini": ini, "fim": fim,
                    "ticker": ticker, "estrategia": nome,
                    "retorno": ret, "ordens": len(res.ordens),
                    "custos": res.custos_total, "maxdd": res.max_drawdown,
                    "reconciliado": res.reconciliado,
                })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_por_acao.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
