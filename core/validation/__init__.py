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
    analise_sensibilidade,
    bootstrap_por_blocos,
    correcao_multiplos_testes,
    deflated_sharpe_ratio,
    metricas_robustez,
    probabilidade_sobreajuste,
    purged_cross_validation,
    sharpe_ratio,
    simulacao_monte_carlo,
    valor_p_empirico,
    walk_forward,
)

__all__ = [
    "JanelaValidacao",
    "ResultadoWalkForward",
    "walk_forward",
    "purged_cross_validation",
    "metricas_robustez",
    "sharpe_ratio",
    "deflated_sharpe_ratio",
    "probabilidade_sobreajuste",
    "bootstrap_por_blocos",
    "simulacao_monte_carlo",
    "valor_p_empirico",
    "correcao_multiplos_testes",
    "analise_sensibilidade",
    "ResultadoValidacaoBacktest",
    "ResultadoPurgedCVBacktest",
    "walk_forward_backtest",
    "purged_cv_backtest",
]
