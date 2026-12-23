"""Benchmarks de desempenho (P2).

Medem o custo de tarefas sobre diferentes quantidades de workers usando
ProcessPoolExecutor, com cache de indicadores para evitar recomputacao.

Constantes de workers suportados: [1, 2, 4, 8, 16, 24, 32].

Estende-se com benchmarks de EXPERIMENTOS FINANCEIROS REAIS: backtests
sobre candles OHLC reais (B3 COTAHIST) executados pelo MotorExecucao, com
cache de candles por-processo para evitar serializacao repetida de grandes
datasets entre tarefas.
"""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from core.execution import ExecucaoConfig
from core.research.dados import avaliar_estrategia
from core.strategies.strategies import ESTRATEGIAS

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


# ---------- BENCHMARK FINANCEIRO REAL ----------

# Cache por-processo para candles: evita serializar candles grandes entre tarefas
# no ProcessPoolExecutor (Windows usa spawn, serializa tudo; o cache aquece uma vez).
_CANDLES_CACHE_WORKER: dict[tuple[str, int, int], list[Any]] = {}
_CANDLES_CACHE_WORKER_LOCK = threading.Lock()


def _carregar_candles_worker(ativo: str, ano_ini: int, ano_fim: int) -> list[Any]:
    """Carrega candles (objetos Candle) uma unica vez por processo worker."""
    with _CANDLES_CACHE_WORKER_LOCK:
        chave = (ativo, ano_ini, ano_fim)
        if chave not in _CANDLES_CACHE_WORKER:
            from core.research.dados import carregar_candles as _cc
            _CANDLES_CACHE_WORKER[chave] = list(_cc(ativo, ano_ini, ano_fim))
        return _CANDLES_CACHE_WORKER[chave]


def _avaliar_backtest_tarefa(
    args: tuple[str, int, int, str, dict[str, Any], dict[str, Any]],
) -> dict[str, Any]:
    """Tarefa top-level para ProcessPoolExecutor (picklável).

    Args:
        args: Tupla (ativo, ano_ini, ano_fim, funcao_nome, params_dict, cfg_dict).

    Returns:
        dict de metricas liquidas + n_operacoes.

    """
    ativo, ano_ini, ano_fim, funcao_nome, params, cfg = args
    # Carrega candles uma vez por processo
    series = _carregar_candles_worker(ativo, ano_ini, ano_fim)
    # Constrói sinal via funcao causal (causial ate i)
    funcao = ESTRATEGIAS[funcao_nome]
    cfg_obj = ExecucaoConfig(**cfg)
    m = avaliar_estrategia(
        series,
        funcao,
        params,
        cfg_obj,
        strategy_id=None,
        version_id=None,
    )
    return m


@dataclass
class _BenchmarkResultados:
    n_workers: int
    tempo_total: float
    n_tarefas: int
    backtests_por_segundo: float
    tempo_medio_por_avaliacao: float
    speedup: float  # vs 1 worker
    eficiencia: float  # speedup / n_workers
    tempo_por_generacao: float  # media * pop_size para geracao de 16 individuos


def executar_benchmark_financeiro(
    n_tarefas: int,
    n_workers_list: list[int] | None = None,
    *,
    ativos: list[str] | None = None,
    anos: tuple[int, int] = (2018, 2022),
    funcao_nome: str = "sma_cross",
    cfg_dict: dict[str, Any] | None = None,
) -> dict[int, _BenchmarkResultados]:
    """Executa benchmarks de backtest paralelos em diferentes worker counts.

    Cada tarefa avalia um individuo da populacao em um ativo/periodo.
    Usa cache por-processo para candles.

    Args:
        n_tarefas: total de tarefas ( individuos x ativos ). Deve ser >= len(n_workers_list).
        n_workers_list: lista de contagens de workers para testar (padrão WORKER_COUNTS).
        ativos: lista de tickers; padrao ITUB4.
        anos: (ano_inicial, ano_final) para o periodo de backtest.
        funcao_nome: nome da estrategia em ESTRATEGIAS.
        cfg_dict: dict com parametros do ExecucaoConfig (serao mergeados com defaults).

    Returns:
        dict n_workers -> _BenchmarkResultados.

    """
    if n_workers_list is None:
        n_workers_list = list(WORKER_COUNTS)
    if ativos is None:
        ativos = ["ITUB4"]
    if cfg_dict is None:
        cfg_dict = {}

    # Configuração base
    cfg_base = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    cfg_final = {k: v for k, v in cfg_base.__dict__.items() if not k.startswith("_")}
    cfg_final.update(cfg_dict)

    # Cria tarefas: (ativo, ano_ini, ano_fim, funcao_nome, params_dict, cfg_dict_json)
    # params basicos da estrategia (por default sma_cross -> fast=10, slow=30)
    params_base = {"fast": 10, "slow": 30}
    # Some tarefas suficientes para ocupar todos os workers: n_tarefas // len(ativos) por ativo
    tarefas: list[tuple[str, int, int, str, dict[str, Any], dict[str, Any]]] = []
    tarefas_por_ativo = max(1, n_tarefas // len(ativos))
    for _ in range(tarefas_por_ativo):
        for a in ativos:
            tarefas.append((a, anos[0], anos[1], funcao_nome, dict(params_base), dict(cfg_final)))

    resultados: dict[int, _BenchmarkResultados] = {}
    # Primeiro roda baseline n_workers=1 para speedup real
    baseline_dt = 0.0
    for nw in n_workers_list:
        t0 = time.perf_counter()
        with ProcessPoolExecutor(max_workers=nw) as ex:
            list(ex.map(_avaliar_backtest_tarefa, tarefas))
        t1 = time.perf_counter()
        dt = t1 - t0
        if nw == 1:
            baseline_dt = dt
        speedup = baseline_dt / dt if dt > 0 else 1.0
        eficiencia = speedup / nw if nw > 0 else 0.0
        bpseg = len(tarefas) / dt if dt > 0 else float("inf")
        pop_size = 16
        tempo_por_avaliacao = dt / len(tarefas) if tarefas else 0.0
        tempo_por_generacao = tempo_por_avaliacao * pop_size

        resultados[nw] = _BenchmarkResultados(
            n_workers=nw,
            tempo_total=dt,
            n_tarefas=len(tarefas),
            backtests_por_segundo=bpseg,
            tempo_medio_por_avaliacao=tempo_por_avaliacao,
            speedup=speedup,
            eficiencia=eficiencia,
            tempo_por_generacao=tempo_por_generacao,
        )
    return resultados


def relatorio_benchmark(resultados: dict[int, _BenchmarkResultados]) -> str:
    """Retorna um relatorio texto formatado dos benchmarks."""
    linhas = [
        f"{'Workers':>8} | {'Tempo(s)':>8} | {'BT/s':>7} | {'Speedup':>9} | {'Eficiencia':>10} | {'T/g(s)':>9}",
        "-" * 75,
    ]
    for _nw, r in sorted(resultados.items()):
        linhas.append(
            f"{r.n_workers:>8} | {r.tempo_total:8.2f} | {r.backtests_por_segundo:7.1f} | "
            f"{r.speedup:9.2f} | {r.eficiencia:10.2%} | {r.tempo_por_generacao:9.2f}"
        )
    return "\n".join(linhas)


__all__ = [
    "WORKER_COUNTS",
    "CacheIndicadores",
    "executar_paralelamente",
    "medir_paralelismo",
    "medir_indicadores",
    "obter_indicador",
    "executar_benchmark_financeiro",
    "relatorio_benchmark",
    "_BenchmarkResultados",
    "_avaliar_backtest_tarefa",
]
