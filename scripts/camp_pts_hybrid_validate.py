"""CAMP-PTS-Hybrid-Validate: valida hybrid_c em multiplos periodos e 20 ativos."""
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

PERIODOS = [
    (2008, 2009, "crise_2008"),
    (2020, 2020, "pandemia_2020"),
    (2021, 2026, "periodo_principal"),
]


def main():
    resultados = []
    for ini, fim, label in PERIODOS:
        series = _carregar_series(ATIVOS_20, ini, fim)
        print(f"\n=== {label} ({ini}-{fim}): {len(series)} ativos ===")
        for nome in ["hybrid_a", "hybrid_b", "hybrid_c"]:
            if nome not in ESTRATEGIAS:
                continue
            params = _default_params(nome)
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

            res = motor.executar(series_motor, sinal, strategy_id=f"{nome}@{label}", gestor=gestor)
            ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
            print(f"  {nome:20s} ret={ret:7.2%} ordens={len(res.ordens):4d} custos={res.custos_total:>9,.0f} "
                  f"maxdd={res.max_drawdown:6.2f}% recon={res.reconciliado}")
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

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_hybrid_validacao.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
