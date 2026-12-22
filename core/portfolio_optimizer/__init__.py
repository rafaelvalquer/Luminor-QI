"""Módulo Portfolio Optimization Engine (P11).

Otimização de carteira (mean-variance/Markowitz, risk parity) e comparação
contra carteiras de referência.
"""

from core.portfolio_optimizer.engine import (
    carteira_equal_weight,
    carteira_max_retorno,
    carteira_minimo_variancia,
    comparar_carteiras,
    otimizacao_mean_variance,
    risk_parity,
)
from core.portfolio_optimizer.models import (
    Carteira,
    ComparacaoCarteiras,
    ResultadoOtimizacao,
)

__all__ = [
    "Carteira",
    "ComparacaoCarteiras",
    "ResultadoOtimizacao",
    "carteira_equal_weight",
    "carteira_minimo_variancia",
    "carteira_max_retorno",
    "otimizacao_mean_variance",
    "risk_parity",
    "comparar_carteiras",
]
