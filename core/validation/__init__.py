"""Módulo Validação Estatística (P8)."""

from core.validation.backtest_integration import (
    ResultadoPurgedCVBacktest,
    ResultadoValidacaoBacktest,
    purged_cv_backtest,
    walk_forward_backtest,
)
from core.validation.engine import (
    JanelaValidacao,
    ResultadoWalkForward,
    metricas_robustez,
    purged_cross_validation,
    walk_forward,
)

__all__ = [
    "JanelaValidacao",
    "ResultadoWalkForward",
    "walk_forward",
    "purged_cross_validation",
    "metricas_robustez",
    "ResultadoValidacaoBacktest",
    "ResultadoPurgedCVBacktest",
    "walk_forward_backtest",
    "purged_cv_backtest",
]
