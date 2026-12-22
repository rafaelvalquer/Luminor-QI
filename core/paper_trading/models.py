"""Modelos do Paper Trading Engine (P15)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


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


@dataclass
class PosicaoPaper:
    """Posição aberta em paper."""

    ticker: str
    quantidade: float
    preco_medio: float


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
    # P&L não realizado (mark-to-market) é calculado a partir das posições e preços atuais

    def pnl_nao_realizado(self, precos_atuais: dict[str, float]) -> float:
        total = 0.0
        for ticker, pos in self.posicoes.items():
            preco = precos_atuais.get(ticker)
            if preco is None:
                continue
            total += (preco - pos.preco_medio) * pos.quantidade
        return total

    def patrimonio(self, precos_atuais: dict[str, float]) -> float:
        return self.caixa + self.pnl_nao_realizado(precos_atuais)


__all__ = ["OrdemPaper", "PosicaoPaper", "CarteiraPaper", "LadoPaper", "StatusOrdemPaper"]
