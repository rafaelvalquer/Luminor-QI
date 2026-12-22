"""Módulo Paper Trading Engine (P15).

Simulação de operações paper (sem broker real) com execução, custos,
posições, P&L realizado/não realizado e defasagem de execução.
"""

from core.paper_trading.engine import PaperTradingEngine
from core.paper_trading.models import (
    CarteiraPaper,
    LadoPaper,
    OrdemPaper,
    PosicaoPaper,
    StatusOrdemPaper,
)

__all__ = [
    "PaperTradingEngine",
    "CarteiraPaper",
    "PosicaoPaper",
    "OrdemPaper",
    "LadoPaper",
    "StatusOrdemPaper",
]
