"""Pesquisa quantitativa: walk-forward real + otimização (Optuna) com split intocado."""

from core.research.optimizacao import (
    Janela,
    ResultadoPesquisa,
    gerar_janelas,
    metricas,
    otimizar_com_optuna,
    pesquisa_walkforward,
)

__all__ = [
    "Janela",
    "ResultadoPesquisa",
    "gerar_janelas",
    "metricas",
    "otimizar_com_optuna",
    "pesquisa_walkforward",
]
