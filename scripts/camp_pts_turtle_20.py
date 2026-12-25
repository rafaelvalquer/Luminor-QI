"""Validacao rapida: turtle 20/10 sem_gestao em 20 ativos, 2021-2026."""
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

ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]


def main():
    series = _carregar_series(ATIVOS_20, 2021, 2026)
    print(f"Series: {len(series)} ativos")

    nome = "turtle_trading"
    params = {"entry_w": 20, "exit_w": 10}
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0003,
        taxa_emolumentos=0.0003,
        slippage=0.001,
        fator_alocacao=0.05,  # 20 ativos x 5% = 100%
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

    res = motor.executar(series_motor, sinal, strategy_id="turtle_20ativos", gestor=gestor)
    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    print(f"turtle 20/10 sem_gestao (20 ativos): ret={ret:7.2%} ordens={len(res.ordens):4d} "
          f"custos={res.custos_total:>9,.0f} maxdd={res.max_drawdown:6.2f}% recon={res.reconciliado}")

    resultado = {
        "periodo": "2021-2026",
        "ativos": len(series),
        "estrategia": "turtle_20_10_sem_gestao_20ativos",
        "retorno": ret,
        "ordens": len(res.ordens),
        "custos": res.custos_total,
        "maxdd": res.max_drawdown,
        "reconciliado": res.reconciliado,
    }
    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_turtle_20ativos.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultado, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
