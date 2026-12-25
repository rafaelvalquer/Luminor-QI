"""Ampliacao progressiva de trials: 15 -> 100 -> 500 -> 1000 por estrategia.

Orcamento computacional: 5 ativos x 4 estrategias x 4 niveis. Converencia
registrada por nivel. Nao reutiliza o teste final para selecionar parametros.
"""
from __future__ import annotations

import json
import os
import sys

import optuna

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_optima import ATIVOS_5, TREINO, TESTE, E_STRAT, _executar, _tune
from core.execution.engine import ExecucaoConfig

NIVEIS = [15, 100, 500, 1000]
ESTRATEGIAS_LISTA = ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]


def main() -> int:
    from scripts.camp_pts_motor import _carregar_series
    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_test = _carregar_series(ATIVOS_5, *TESTE)
    print(f"Treino: {len(series_train)} ativos | Teste: {len(series_test)} ativos", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0, desfase_execucao=1,
    )

    resultados = []
    for nome in ESTRATEGIAS_LISTA:
        if nome not in E_STRAT:
            continue
        print(f"\n=== {nome} ===", flush=True)
        for n_trials in NIVEIS:
            print(f"  trials={n_trials}", flush=True)
            try:
                best_opt, best_train = _tune(nome, series_train, cfg, n_trials)
                r = _executar(series_test, nome, best_opt, cfg)
                resultados.append({
                    "estrategia": nome, "trials": n_trials,
                    "best_params_optuna": best_opt,
                    "params_estrategia": E_STRAT[nome](best_opt),
                    "treino": best_train,
                    "teste_status": r["status"],
                    "teste": r["retorno"],
                    "ordens_teste": r["ordens"],
                    "detalhe": r["detalhe"],
                })
                print(f"    treino={best_train:+.2%} teste={r['retorno'] if r['retorno'] is not None else 'N/A'} "
                      f"ordens={r['ordens']} status={r['status']}", flush=True)
            except Exception as exc:
                print(f"    ERRO: {exc}", flush=True)
                resultados.append({"estrategia": nome, "trials": n_trials, "erro": str(exc)})

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_optima_ambiente.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
