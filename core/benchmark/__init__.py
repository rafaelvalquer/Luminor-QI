"""V7.1 — Financial Benchmark Engine (ETAPA 2).

Módulos:
- metrics: desempenho/alfa/beta/risco (core.benchmark.metrics)
- cdi: curva patrimonial CDI e cenários (core.benchmark.cdi)
- ibov: curva do Ibovespa (fonte dedicada; SGS 7 indisponivel)
- buyhold: Buy & Hold financeiro com eventos/proventos e patrimonio
"""
from .metrics import (medir_tudo, alfa_beta, sharpe, sortino, max_drawdown,
    cagr, retorno_acumulado, tracking_error, information_ratio, expected_shortfall,
    ulcer_index, recovery_factor, omega, capture_ratios, treynor, downside_deviation)
from .cdi import (curva_cdi, curva_cdi_multi_cenarios, CenarioCDI,
    CENARIOS_PADRAO, fator_diario, verificar_serie_cdi)
from .ibov import curva_e_metricas, carregar_ibov, FonteIndisponivel
from .buyhold import simular_buyhold, BuyHoldConfig
from .cash_allocation import (simular_alocacao, PoliticaCaixa, fator_caixa_diario,
    vantagem_esperada, exposicao_desde_vantagem)

__all__ = [
    "medir_tudo", "alfa_beta", "sharpe", "sortino", "max_drawdown", "cagr",
    "retorno_acumulado", "tracking_error", "information_ratio", "expected_shortfall",
    "ulcer_index", "recovery_factor", "omega", "capture_ratios", "treynor",
    "downside_deviation", "curva_cdi", "curva_cdi_multi_cenarios", "CenarioCDI",
    "CENARIOS_PADRAO", "fator_diario", "verificar_serie_cdi", "curva_e_metricas", "carregar_ibov",
    "FonteIndisponivel", "simular_buyhold", "BuyHoldConfig",
    "simular_alocacao", "PoliticaCaixa", "fator_caixa_diario",
    "vantagem_esperada", "exposicao_desde_vantagem",
]
