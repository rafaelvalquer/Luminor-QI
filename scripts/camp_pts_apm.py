"""CAMP-PTS-APM: realizacao parcial e gestao adaptativa (P3).

Testa as melhores estrategias com gestao de posicao:
- Sem gestao (apenas sinal de saida)
- Stop + alvo fixos
- Stop + alvo + trailing ATR
- Realizacao parcial (etapas)
- Realizacao parcial + trailing

Identifica se a gestao de posicao melhora o resultado liquido apos custos.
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
from core.execution.gestor_posicao import gestor_stop_alvo, gestor_realizacao_parcial
from core.research.dados import _construir_sinal

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

CENIOS = [
    {"nome": "sem_gestao", "stop": 0.0, "alvo": 0.0, "trailing": 0.0, "etapas": None},
    {"nome": "stop_alvo", "stop": 0.05, "alvo": 0.10, "trailing": 0.0, "etapas": None},
    {"nome": "stop_alvo_trailing", "stop": 0.05, "alvo": 0.10, "trailing": 0.03, "etapas": None},
    {"nome": "parcial_25pct_2pct", "stop": 0.05, "alvo": 0.10, "trailing": 0.0,
     "etapas": [{"retorno": 0.02, "fracao": 0.25, "ajuste_stop": True}]},
    {"nome": "parcial_50pct_5pct", "stop": 0.05, "alvo": 0.10, "trailing": 0.0,
     "etapas": [{"retorno": 0.05, "fracao": 0.50, "ajuste_stop": True}]},
    {"nome": "parcial_dupla", "stop": 0.05, "alvo": 0.10, "trailing": 0.0,
     "etapas": [
         {"retorno": 0.03, "fracao": 0.33, "ajuste_stop": True},
         {"retorno": 0.06, "fracao": 0.33, "ajuste_stop": False},
     ]},
    {"nome": "parcial_dupla_trailing", "stop": 0.05, "alvo": 0.10, "trailing": 0.03,
     "etapas": [
         {"retorno": 0.03, "fracao": 0.33, "ajuste_stop": True},
         {"retorno": 0.06, "fracao": 0.33, "ajuste_stop": False},
     ]},
]

MELHORES = ["breakout", "turtle_trading", "adx", "sma_cross_adx", "donchian_breakout"]


def main():
    series = _carregar_series(ATIVOS_5, 2021, 2026)
    print(f"Series: {len(series)} ativos")

    resultados = []
    for nome in MELHORES:
        params = _default_params(nome)
        for cenario in CENIOS:
            cfg = ExecucaoConfig(
                capital_inicial=1_000_000.0,
                taxa_corretagem=0.0003,  # 0.03% por lado
                taxa_emolumentos=0.0003,  # 0.03% por lado
                slippage=0.001,
                fator_alocacao=0.20,
                stop_pct=cenario["stop"],
                alvo_pct=cenario["alvo"],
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

            def make_gestor(cen=cenario):
                def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                           stop=cen["stop"], alvo=cen["alvo"], trailing=cen["trailing"],
                           etapas=cen["etapas"]):
                    gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                                     stop_pct=stop, alvo_pct=alvo, trailing_pct=trailing)
                    if etapas:
                        gestor_realizacao_parcial(estado, ts, precos_ts, altas_ts,
                                                  baixas_ts, aberturas_ts, etapas=etapas)
                return gestor

            res = motor.executar(series_motor, sinal,
                                 strategy_id=f"{nome}@{cenario['nome']}",
                                 gestor=make_gestor())
            ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
            n_ordens = len(res.ordens)
            print(f"{nome:22s} {cenario['nome']:24s} ret={ret:7.2%} ordens={n_ordens:4d} "
                  f"custos={res.custos_total:>9,.0f} maxdd={res.max_drawdown:6.2f}% recon={res.reconciliado}")
            resultados.append({
                "estrategia": nome,
                "cenario": cenario["nome"],
                "retorno": ret,
                "ordens": n_ordens,
                "custos": res.custos_total,
                "maxdd": res.max_drawdown,
                "reconciliado": res.reconciliado,
            })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_apm_gestao.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
