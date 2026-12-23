"""Benchmarks de desempenho (P2).

Medem o custo de tarefas sobre diferentes quantidades de workers usando
ProcessPoolExecutor, com cache de indicadores para evitar recomputacao.

Constantes de workers suportados: [1, 2, 4, 8, 16, 24, 32].
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Callable, Sequence

WORKER_COUNTS: list[int] = [1, 2, 4, 8, 16, 24, 32]


def _tarefa(item: tuple[int, Callable[[Any], Any], Any]) -> tuple[int, Any]:
    """Item executavel para ProcessPoolExecutor (funcao e entrada no pickle)."""
    idx, funcao, entrada = item
    return idx, funcao(entrada)


def executar_paralelamente(
    funcao: Callable[[Any], Any],
    entradas: Sequence[Any],
    n_workers: int,
) -> dict[int, Any]:
    """Executa `funcao` sobre cada entrada, em paralelo com n_workers.

    Retorna {indice: resultado}. Com n_workers=1 roda sequencialmente.
    """
    n = len(entradas)
    if n == 0:
        return {}
    n_workers = max(1, min(int(n_workers), n))
    if n_workers <= 1:
        return {i: funcao(e) for i, e in enumerate(entradas)}
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        resultados = list(ex.map(_tarefa, [(i, funcao, e) for i, e in enumerate(entradas)]))
    return dict(resultados)


def medir_paralelismo(
    funcao: Callable[[Any], Any],
    entradas: Sequence[Any],
    n_workers: int,
) -> float:
    """Mede o tempo (segundos) de executar `funcao` com n_workers."""
    t0 = time.perf_counter()
    executar_paralelamente(funcao, entradas, n_workers)
    return time.perf_counter() - t0


class CacheIndicadores:
    """Cache thread-safe para resultados de indicadores por chave."""

    def __init__(self, maxsize: int = 256) -> None:
        """Inicializa o cache com tamanho maximo `maxsize`."""
        self._maxsize = maxsize
        self._cache: OrderedDict[Any, Any] = OrderedDict()
        self._lock = threading.Lock()

    def obter(self, chave: Any, gerar: Callable[[], Any]) -> Any:
        """Retorna o valor cacheado para `chave`, calculando via `gerar` na primeira vez."""
        with self._lock:
            if chave in self._cache:
                self._cache.move_to_end(chave)
                return self._cache[chave]
        valor = gerar()
        with self._lock:
            self._cache[chave] = valor
            while len(self._cache) > self._maxsize:
                self._cache.popitem(last=False)
        return valor


def obter_indicador(
    indicadores: dict[str, Callable[[Sequence[float]], Any]],
    serie_id: Any,
    nome: str,
    serie: Sequence[float],
    cache: CacheIndicadores | None = None,
) -> Any:
    """Obtém um indicador de uma serie, usando (e preenchendo) o cache."""
    cache = cache if cache is not None else CacheIndicadores()
    chave = (serie_id, nome)

    def gerar() -> Any:
        return indicadores[nome](serie)

    return cache.obter(chave, gerar)


def _calcular_indicador_item(item: tuple[int, str, Sequence[float], dict[str, Callable[[Sequence[float]], Any]]]) -> Any:
    """Item top-level para ProcessPoolExecutor: calcula um indicador."""
    idx, nome, serie, indicadores = item
    return indicadores[nome](serie)


def medir_indicadores(
    indicadores: dict[str, Callable[[Sequence[float]], Any]],
    series: Sequence[Sequence[float]],
    n_workers: int,
) -> dict[str, float]:
    """Mede o tempo de computar indicadores para `series` com n_workers.

    Cada (indice, indicador) e' calculado uma unica vez.
    """
    entradas = [
        (i, nome, series[i], indicadores)
        for i in range(len(series))
        for nome in indicadores
    ]
    t0 = time.perf_counter()
    executar_paralelamente(_calcular_indicador_item, entradas, n_workers)
    return {"tempo": time.perf_counter() - t0, "n_entradas": len(entradas), "n_workers": n_workers}


__all__ = [
    "WORKER_COUNTS",
    "CacheIndicadores",
    "executar_paralelamente",
    "medir_paralelismo",
    "medir_indicadores",
    "obter_indicador",
]
