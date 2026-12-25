"""CAMP-PTS-Regime: estrategias condicionadas ao regime (P5-21).

Testa:
- regime_turtle: Turtle apenas em tendencia (ADX >= 25)
- regime_reversao: Reversao apenas em lateral (ADX <= 15)
- regime_adaptativo: Turtle em tendencia, Reversao em lateral, CDI otherwise

Hipotese: ficar em CDI quando nao ha edge pode superar o CDI puro.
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

REGIME_STRATEGIES = ["regime_turtle", "regime_reversao", "regime_adaptativo"]

# Comparacao com estrategias puras
BASE_STRATEGIES = ["turtle_trading", "reversao_media"]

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

        for nome in REGIME_STRATEGIES + BASE_STRATEGIES:
            if nome not in ESTRATEGIAS:
                continue
            params = {}
            if nome == "regime_turtle":
                params = {"entry_w": 20, "exit_w": 10, "adx_w": 14, "adx_trend": 25.0}
            elif nome == "regime_reversao":
                params = {"window": 20, "adx_w": 14, "adx_lateral": 15.0}
            elif nome == "regime_adaptativo":
                params = {"t_entry_w": 20, "t_exit_w": 10, "r_window": 20,
                          "adx_w": 14, "adx_trend": 25.0, "adx_lateral": 15.0}
            elif nome == "turtle_trading":
                params = {"entry_w": 20, "exit_w": 10}
            elif nome == "reversao_media":
                params = {"window": 20}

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
            sinais = {}
            series_motor = {}
            for ticker, (candles, ohlc) in series.items():
                sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
                series_motor[ticker] = ohlc

            def sinal(ticker, ts, preco):
                return sinais[ticker](ticker, ts, preco)

            motor = MotorExecucao(cfg)
            def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts):
                gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                                 stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

            res = motor.executar(series_motor, sinal, strategy_id=f"{nome}@{label}", gestor=gestor)
            ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
            print(f"  {nome:22s} ret={ret:7.2%} ordens={len(res.ordens):4d} "
                  f"custos={res.custos_total:>9,.0f} maxdd={res.max_drawdown:6.2f}% recon={res.reconciliado}")
            resultados.append({
                "periodo": label,
                "ini": ini,
                "fim": fim,
                "ativos": len(series),
                "estrategia": nome,
                "retorno": ret,
                "ordens": len(res.ordens),
                "custos": res.custos_total,
                "maxdd": res.max_drawdown,
                "reconciliado": res.reconciliado,
            })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_regime.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
