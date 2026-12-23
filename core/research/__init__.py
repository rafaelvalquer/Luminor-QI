"""Pesquisa quantitativa: walk-forward real + otimização (Optuna) com split intocado."""

from core.research.benchmark import (
    WORKER_COUNTS,
    CacheIndicadores,
    executar_paralelamente,
    medir_indicadores,
    medir_paralelismo,
    obter_indicador,
)
from core.research.evolucao import (
    EvolucaoResultados,
    Indiv,
    combinar_indicadores,
    cruzamento,
    especializar,
    evoluir,
    gerar_individuo,
    pesquisa_evolutiva,
)
from core.research.optimizacao import (
    Janela,
    ResultadoPesquisa,
    gerar_janelas,
    metricas,
    otimizar_com_optuna,
    pesquisa_walkforward,
)

__all__ = [
    "CacheIndicadores",
    "WORKER_COUNTS",
    "EvolucaoResultados",
    "Indiv",
    "Janela",
    "ResultadoPesquisa",
    "combinar_indicadores",
    "cruzamento",
    "especializar",
    "evoluir",
    "executar_paralelamente",
    "gerar_individuo",
    "gerar_janelas",
    "medir_indicadores",
    "medir_paralelismo",
    "metricas",
    "obter_indicador",
    "otimizar_com_optuna",
    "pesquisa_evolutiva",
    "pesquisa_walkforward",
]
