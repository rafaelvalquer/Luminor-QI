"""CAMP-PTS-WalkForward: validacao out-of-sample de estrategias de regime no MotorExecucao.

Divide o periodo em janelas treino/teste (ex: 3 anos treino, 1 ano teste).
Para cada janela de teste, executa regime_turtle, regime_reversao, regime_adaptativo,
turtle_trading e reversao_media com MotorExecucao e reporta retorno OOS vs CDI.

Objetivo: verificar se alguma estrategia de regime e robusta fora da amostra
e se consegue superar o CDI em qualquer janela OOS.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd

from scripts.camp_pts_motor import _carregar_series, ATIVOS_5, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal

# Periodos de teste (janelas OOS): treino anterior, teste a seguir
# Usamos 2015-2020 como treino inicial e testamos janelas subsequentes
WINDOWS = [
    (2021, 2022, "treino_2015_2020_teste_2021_2022"),
    (2023, 2024, "treino_2015_2022_teste_2023_2024"),
    (2025, 2026, "treino_2015_2024_teste_2025_2026"),
    (2021, 2026, "periodo_completo_2021_2026"),
]

STRATEGIES = [
    ("regime_turtle", {"entry_w": 20, "exit_w": 10, "adx_w": 14, "adx_trend": 25.0}),
    ("regime_reversao", {"window": 20, "adx_w": 14, "adx_lateral": 15.0}),
    ("regime_adaptativo", {"t_entry_w": 20, "t_exit_w": 10, "r_window": 20,
                           "adx_w": 14, "adx_trend": 25.0, "adx_lateral": 15.0}),
    ("turtle_trading", {"entry_w": 20, "exit_w": 10}),
    ("reversao_media", {"window": 20}),
]


def _run_strategy(ticker, candles, ohlc, nome, params, ini, fim):
    """Executa uma estrategia em um periodo usando MotorExecucao."""
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0003,
        taxa_emolumentos=0.0003,
        slippage=0.001,
        fator_alocacao=1.0,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
    )
    sinais = {ticker: _construir_sinal(ESTRATEGIAS[nome], params, candles)}
    series_motor = {ticker: ohlc}

    def sinal(tkr, ts, preco, _s=sinais[ticker]):
        return _s(tkr, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0,
                         trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    res = motor.executar(series_motor, sinal,
                         strategy_id=f"{nome}@{ticker}", gestor=gestor)
    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    return {
        "ticker": ticker, "estrategia": nome, "ini": ini, "fim": fim,
        "retorno": ret, "ordens": len(res.ordens),
        "custos": res.custos_total, "maxdd": res.max_drawdown,
        "reconciliado": res.reconciliado,
    }


def main():
    resultados = []
    for ini, fim, label in WINDOWS:
        print(f"\n=== Janela {label} ({ini}-{fim}) ===", flush=True)
        series = _carregar_series(ATIVOS_5, ini, fim)
        print(f"  {len(series)} ativos carregados", flush=True)

        for ticker in sorted(series.keys()):
            candles, ohlc = series[ticker]
            for nome, params in STRATEGIES:
                if nome not in ESTRATEGIAS:
                    continue
                try:
                    r = _run_strategy(ticker, candles, ohlc, nome, params, ini, fim)
                    resultados.append(r)
                    print(f"  {ticker:6s} {nome:22s} ret={r['retorno']:+7.2%} "
                          f"ordens={r['ordens']:4d} maxdd={r['maxdd']:6.2f}% "
                          f"recon={r['reconciliado']}", flush=True)
                except Exception as e:
                    print(f"  {ticker:6s} {nome:22s} ERRO: {e}", flush=True)

    # Resumo por estrategia (agregado por janela)
    print("\n\n=== RESUMO POR ESTRATEGIA (medio por janela) ===", flush=True)
    df = pd.DataFrame(resultados)
    for nome in df["estrategia"].unique():
        sub = df[df["estrategia"] == nome]
        print(f"  {nome:22s} ret_medio={sub['retorno'].mean():+7.2%} "
              f"ret_mediano={sub['retorno'].median():+7.2%} "
              f"maxdd_medio={sub['maxdd'].mean():6.2f}% "
              f"ordens_tot={int(sub['ordens'].sum()):5d} "
              f"n={len(sub)}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_walkforward.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)


if __name__ == "__main__":
    main()
