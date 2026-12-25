"""CAMP-PTS-PorAcao-20: resultados individuais por ação com 20 ativos.

Usa parâmetros otimizados do Optuna:
- sma_cross_adx: fast=34, slow=48, adx_lim=18.9
- turtle_trading: entry_w=61, exit_w=9
- donchian_breakout: window=55
- breakout: window=96

Executa por ativo (carteira unica) para mascarar underperformance individual.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.strategies.strategies import ESTRATEGIAS

ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

# Parâmetros otimizados do Optuna (treino 2021-2024)
STRATEGIES = [
    ("sma_cross_adx", {"fast": 34, "slow": 48, "adx_w": 14, "adx_lim": 18.9}),
    ("turtle_trading", {"entry_w": 61, "exit_w": 9}),
    ("donchian_breakout", {"window": 55}),
    ("breakout", {"window": 96}),
    ("sma_cross", {"fast": 20, "slow": 60}),
]

PERIODOS = [
    (2021, 2026, "principal"),
    (2008, 2009, "crise_2008"),
    (2020, 2020, "pandemia_2020"),
]


def main() -> int:
    resultados = []
    for ini, fim, label in PERIODOS:
        print(f"\n=== {label} ({ini}-{fim}) ===", flush=True)
        series = _carregar_series(ATIVOS_20, ini, fim)
        print(f"Series: {len(series)}/{len(ATIVOS_20)} ativos", flush=True)
        for nome, params in STRATEGIES:
            if nome not in ESTRATEGIAS:
                continue
            cfg = ExecucaoConfig(
                capital_inicial=1_000_000.0, taxa_corretagem=0.0003,
                taxa_emolumentos=0.0003, slippage=0.001, fator_alocacao=0.20,
                stop_pct=0.0, alvo_pct=0.0, desfase_execucao=1,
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
                # Desagregado: rodar por ativo (carteira unica)
                for ticker in series_motor:
                    sol = motor.executar({ticker: series_motor[ticker]}, sinal,
                                         strategy_id=f"{nome}@{label}@{ticker}", gestor=gestor)
                    ret = (sol.patrimonio_final / cfg.capital_inicial - 1.0)
                    resultados.append({
                        "periodo": label, "ativo": ticker, "estrategia": nome,
                        "params": params, "retorno": ret, "ordens": len(sol.ordens),
                        "custos": sol.custos_total, "maxdd": sol.max_drawdown,
                    })
            except Exception as exc:
                print(f"  ERRO {nome}@{label}: {exc}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_por_acao_20.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out} ({len(resultados)} resultados)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
