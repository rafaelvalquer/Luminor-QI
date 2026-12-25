"""CAMP-PTS-Turtle-OOS: validacao fora da amostra do Turtle Trading.

Testa turtle 20/10 sem_gestao em multiplos periodos:
- 2008-2009 (crise financeira)
- 2020 (pandemia)
- 2021-2026 (periodo principal - in-sample)

Objetivo: verificar se o resultado +18,76% e robusto ou apenas sorte do periodo principal.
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

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

PERIODOS = [
    (2008, 2009, "crise_2008_2009"),
    (2020, 2020, "pandemia_2020"),
    (2021, 2026, "principal_2021_2026"),
]


def main():
    resultados = []
    for ini, fim, label in PERIODOS:
        series = _carregar_series(ATIVOS_5, ini, fim)
        print(f"\n=== {label} ({ini}-{fim}): {len(series)} ativos ===")

        # Turtle 20/10 sem_gestao
        nome = "turtle_trading"
        params = {"entry_w": 20, "exit_w": 10}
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

        res = motor.executar(series_motor, sinal, strategy_id=f"turtle@{label}", gestor=gestor)
        ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
        print(f"  turtle 20/10 sem_gestao: ret={ret:7.2%} ordens={len(res.ordens):4d} "
              f"custos={res.custos_total:>9,.0f} maxdd={res.max_drawdown:6.2f}% recon={res.reconciliado}")
        resultados.append({
            "periodo": label,
            "ini": ini,
            "fim": fim,
            "ativos": len(series),
            "estrategia": "turtle_20_10_sem_gestao",
            "retorno": ret,
            "ordens": len(res.ordens),
            "custos": res.custos_total,
            "maxdd": res.max_drawdown,
            "reconciliado": res.reconciliado,
        })

        # Turtle 55/10 sem_gestao (outro parametro)
        params2 = {"entry_w": 55, "exit_w": 10}
        sinais2 = {}
        for ticker, (candles, ohlc) in series.items():
            sinais2[ticker] = _construir_sinal(ESTRATEGIAS[nome], params2, candles)

        def sinal2(ticker, ts, preco):
            return sinais2[ticker](ticker, ts, preco)

        res2 = motor.executar(series_motor, sinal2, strategy_id=f"turtle55@{label}", gestor=gestor)
        ret2 = (res2.patrimonio_final / cfg.capital_inicial - 1.0)
        print(f"  turtle 55/10 sem_gestao: ret={ret2:7.2%} ordens={len(res2.ordens):4d} "
              f"custos={res2.custos_total:>9,.0f} maxdd={res2.max_drawdown:6.2f}% recon={res2.reconciliado}")
        resultados.append({
            "periodo": label,
            "ini": ini,
            "fim": fim,
            "ativos": len(series),
            "estrategia": "turtle_55_10_sem_gestao",
            "retorno": ret2,
            "ordens": len(res2.ordens),
            "custos": res2.custos_total,
            "maxdd": res2.max_drawdown,
            "reconciliado": res2.reconciliado,
        })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_turtle_oos.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
