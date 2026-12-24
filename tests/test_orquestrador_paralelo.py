"""Testes do orquestrador paralelo (V7.3): dedupe, isolamento de falhas,
equivalencia de resultados 1 vs multi-workers, limite de workers/thread limits.

Tarefas sao funcoes de modulo (tarefas_exemplo) para spawn/pickle seguro no Windows.
"""
import os
import pytest

from core.research.orquestrador_paralelo import (Tarefa, run_orquestrado,
    comparar_1_8_16, _set_thread_limits)
from core.research import tarefas_exemplo as T


def test_sequencial_e_parallel_equivalentes():
    entradas = list(range(50))
    t1 = [Tarefa(e, T.dobra) for e in entradas]
    r1 = run_orquestrado(t1, n_workers=1)
    r4 = run_orquestrado(t1, n_workers=4)
    assert r1["metricas"]["n_ok"] == 50
    assert r4["metricas"]["n_ok"] == 50
    assert r1["resultados"] == r4["resultados"]
    assert r4["metricas"]["n_workers"] == 4


def test_deduplicacao():
    t = Tarefa(5, T.dobra)
    t2 = Tarefa(5, T.dobra)
    assert t.tarefa_id == t2.tarefa_id
    r = run_orquestrado([t, t2], n_workers=4)
    assert r["metricas"]["n_tarefas"] == 1
    assert r["metricas"]["deduplicados"] == 1


def test_falha_isolada():
    t = [Tarefa(i, T.falha) for i in range(6)]  # i==3 falha
    r = run_orquestrado(t, n_workers=4)
    assert r["metricas"]["n_ok"] == 5
    assert len(r["falhas"]) == 1
    assert "boom" in r["falhas"][0]["erro"]


def test_retry_falhas():
    t = [Tarefa(i, T.falha) for i in range(6)]
    r = run_orquestrado(t, n_workers=4, retry_falhas=1)
    # falha deterministica (i==3) nao se resolve; ok=5 mesmo com retry
    assert r["metricas"]["n_ok"] == 5
    assert len(r["falhas"]) == 1


def test_worker_budget_limita():
    t = [Tarefa(i, T.dobra) for i in range(30)]
    r = run_orquestrado(t, n_workers=32, worker_budget=8)
    assert r["metricas"]["n_workers"] == 8


def test_thread_limits_configureis():
    _set_thread_limits()
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "NUMEXPR_NUM_THREADS"):
        assert os.environ.get(v) == "1"


def test_tarefa_financeira_deterministica():
    # tarefa financeira reproduzivel entre workers (1 vs 4)
    entrada = {"capital": 1000.0, "rets": [0.001, -0.002, 0.003], "taxa": 0.001}
    t = [Tarefa(entrada, T.backtest_simples) for _ in range(20)]
    r1 = run_orquestrado(t, n_workers=1)
    r4 = run_orquestrado(t, n_workers=4)
    assert r1["resultados"] == r4["resultados"]
    assert all(v == r1["resultados"][t[0].tarefa_id] for v in r4["resultados"].values())


def test_comparar_1_8_16_equivalente():
    t = [Tarefa(i, T.dobra) for i in range(40)]
    out = comparar_1_8_16(t, workers_list=(1, 4, 8), worker_budget=8)
    assert out["equivalentes_todos"] is True
    for nw, c in out["comparacoes"].items():
        assert c["resultados_iguais_a_1worker"] is True
        assert c["n_falhas"] == 0
