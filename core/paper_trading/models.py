"""Modelos do Paper Trading Engine (P15)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from core.execution.models import PosicaoPaper, TradeLedger


class LadoPaper(str, Enum):
    COMPRA = "compra"
    VENDA = "venda"


class StatusOrdemPaper(str, Enum):
    EXECUTADA = "executada"
    REJEITADA = "rejeitada"
    PENDENTE = "pendente"


@dataclass
class OrdemPaper:
    """Ordem paper simulada."""

    id: str
    ticker: str
    lado: LadoPaper
    quantidade: float
    preco: float  # preço de execução (com slippage)
    timestamp: datetime
    status: StatusOrdemPaper = StatusOrdemPaper.PENDENTE
    custo: float = 0.0  # custo efetivamente debitado (corretagem+emolumentos+slippage)
    observacoes: str = ""
    strategy_id: Optional[str] = None
    version_id: Optional[str] = None


@dataclass
class CarteiraPaper:
    """Carteira paper: caixa, posições e histórico."""

    capital_inicial: float
    caixa: float
    posicoes: dict[str, PosicaoPaper] = field(default_factory=dict)
    ordens: list[OrdemPaper] = field(default_factory=list)
    # P&L realizado acumulado (soma de realized das vendas/fechamentos)
    pnl_realizado: float = 0.0
    custos_total: float = 0.0
    # Equity curve (patrimônio por ponto de avaliação, inclui capital_inicial)
    equity_curve: list[float] = field(default_factory=list)
    # Ledger de trades fechados (atribuição de performance P16)
    trade_ledger: list[TradeLedger] = field(default_factory=list)
    strategy_id: Optional[str] = None
    version_id: Optional[str] = None
    # P&L não realizado (mark-to-market) é calculado a partir das posições e preços atuais

    def pnl_nao_realizado(self, precos_atuais: dict[str, float]) -> float:
        """Variação (mark-to-market) das posições vs preço médio de aquisição.

        NÃO é o patrimônio: use `patrimonio` (caixa + custo de mercado das posições).
        """
        total = 0.0
        for ticker, pos in self.posicoes.items():
            preco = precos_atuais.get(ticker)
            if preco is None:
                continue
            total += (preco - pos.preco_medio) * pos.quantidade
        return total

    def patrimonio(self, precos_atuais: dict[str, float]) -> float:
        """Patrimônio = caixa + Σ(quantidade * preço de mercado).

        O caixa já está líquido das custódias das posições, então a posição entra
        pelo valor de MERCADO (não pela variação) — sem duplicar/subtrair a base.
        """
        total = self.caixa
        for ticker, pos in self.posicoes.items():
            preco = precos_atuais.get(ticker)
            if preco is None:
                # Sem preço de mercado: usa preço médio (evita zerar posição)
                preco = pos.preco_medio
            total += pos.quantidade * preco
        return total


__all__ = [
    "OrdemPaper",
    "PosicaoPaper",
    "CarteiraPaper",
    "LadoPaper",
    "StatusOrdemPaper",
    "TradeLedger",
]
