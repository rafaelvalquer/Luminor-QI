"""Verificacao inicial (P19): experimentos financeiros identicos em 1/8/16 workers.

Compara resultados financeiros/estatisticos (igualdade), tempo total, tarefas
validas/min, e registra utilizacao/metricas. Curto e objetivo: confirmar funcionamento
e equivalencia, NAO virar novo benchmark computacional.

Uso: python scripts/camp_parallel_verify.py --workers 1,8,16 --out reports/research
"""
from __future__ import annotations

import argparse
import os
import sys
import json
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.orquestrador_paralelo import (Tarefa, run_orquestrado,
    comparar_1_8_16, _set_thread_limits)
from core.research import tarefas_exemplo as T


def montar_tarefas(n_por_config=10):
    """Tarefas: avaliacoes de config APM + backtests simples (deterministicas)."""
    tarefas = []
    for i in range(n_por_config):
        tarefas.append(Tarefa({"pct": 0.2 + 0.05 * (i % 5), "alvos": [0.03, 0.06, 0.10]},
                             T.apm_config_eval, meta={"tipo": "apm"}))
        tarefas.append(Tarefa({"capital": 1000.0 + i, "rets": [0.001, -0.002, 0.003, 0.001],
                             "taxa": 0.001}, T.backtest_simples, meta={"tipo": "bt"}))
    # dedupe natural via hash; manter algumas duplicatas para medir dedupe
    tarefas.append(tarefas[0])
    return tarefas


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", default="1,8,16")
    ap.add_argument("--out", default="reports/research")
    ap.add_argument("--n", type=int, default=10)
    args = ap.parse_args()
    _set_thread_limits()
    os.makedirs(args.out, exist_ok=True)

    tarefas = montar_tarefas(args.n)
    workers = [int(x) for x in args.workers.split(",")]
    print(f"tarefas (com duplicatas): {len(tarefas)}; workers: {workers}")

    # comparacao 1 vs 8 vs 16 (e 24/32 se solicitado)
    out = comparar_1_8_16(tarefas, workers_list=tuple(workers), worker_budget=16)
    print(f"equivalentes_todos: {out['equivalentes_todos']}")

    linhas = ["# EXPERIMENT_THROUGHPUT.md — Verificacao paralela 1/8/16 (P19)\n",
              "Tarefas financeiras deterministicas (APM config eval + backtest simples).",
              "Objetivo: confirmar equivalencia de resultados e medir throughput/tempo.",
              f"Tarefas (com duplicatas): {len(tarefas)}; dedupe via hash.\n",
              "| workers | n_tarefas(dedup) | n_ok | n_falhas | tempo_s | validas/min | n_workers | iguais_1worker |",
              "|---|---|---|---|---|---|---|---|"]
    for nw, c in out["comparacoes"].items():
        m = c["metricas"]
        linhas.append(f"| {nw} | {m['n_tarefas']} | {m['n_ok']} | {m['n_falhas']} | "
                  f"{m['tempo_total_s']} | {m['tarefas_validas_min']} | {m['n_workers']} | "
                  f"{c['resultados_iguais_a_1worker']} |")
    linhas.append(f"\nEquivalentes entre configs: {out['equivalentes_todos']}")
    with open(os.path.join(args.out, "EXPERIMENT_THROUGHPUT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    # status / utilizacao
    status = ["# PARALLEL_RESEARCH_STATUS.md — Status do orquestrador (V7.3)\n",
              "Orcamento global de workers (default 16; 4/8/12/16/24/32 configuraveis).",
              "Thread limits OMP/OPENBLAS/MKL/NUMEXPR=1 para evitar oversubscription.",
              "Deduplicacao por hash; isolamento de falha por tarefa; retry opcional;",
              "persistencia JSON; checkpoint via salvar=. Ver orquestrador_paralelo.py.\n",
              "## Verificacao 1/8/16", "",
              f"- equivalentes_todos: {out['equivalentes_todos']}", "",
              "| workers | tempo_s | validas/min | n_ok | n_falhas | iguais_1worker |",
              "|---|---|---|---|---|---|"]
    for nw, c in out["comparacoes"].items():
        m = c["metricas"]
        status.append(f"| {nw} | {m['tempo_total_s']} | {m['tarefas_validas_min']} | "
                  f"{m['n_ok']} | {m['n_falhas']} | {c['resultados_iguais_a_1worker']} |")
    with open(os.path.join(args.out, "PARALLEL_RESEARCH_STATUS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(status))

    # computational utilization (snapshot)
    util = ["# COMPUTATIONAL_UTILIZATION.md — Snapshot de recursos\n",
            f"- plataforma: {__import__('platform').platform()}",
            f"- python: {__import__('platform').python_version()}",
            "- thread limits: OMP/OPENBLAS/MKL/NUMEXPR=1 (nos workers via initializer)",
            "- orcamento global de workers: 16 (configuravel)"]
    with open(os.path.join(args.out, "COMPUTATIONAL_UTILIZATION.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(util))

    print("-> reports/research/EXPERIMENT_THROUGHPUT.md, PARALLEL_RESEARCH_STATUS.md, COMPUTATIONAL_UTILIZATION.md")
    return 0 if out["equivalentes_todos"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
