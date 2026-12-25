"""Modelos compartilhados de posição e resultado (sem dependências circulares)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class PosicaoPaper:
    """Posição aberta (compartilhada por motor de execução e paper trading)."""

    ticker: str
    quantidade: float
    preco_medio: float


@dataclass
class TradeLedger:
    """Registro imutável de um ciclo completo compra→venda (ou posição aberta).

    Usado para atribuição de performance por estratégia/versão (P16) e para
    reconstruir P&L realizado por trade sem dependência de estado mutável.
    """

    trade_id: str
    strategy_id: Optional[str] = None
    version_id: Optional[str] = None
    ticker: str = ""
    lado_entrada: str = "compra"  # "compra" | "venda"
    preco_entrada: float = 0.0
    preco_saida: Optional[float] = None  # None = posição ainda aberta
    quantidade: float = 0.0
    custo_entrada: float = 0.0
    custo_saida: float = 0.0  # 0.0 se ainda aberta
    pnl_realizado: Optional[float] = None  # None se ainda aberta
    timestamp_entrada: object = None
    timestamp_saida: Optional[object] = None
    motivo_saida: str = ""  # ex: "alvo", "stop", "liquidacao_final", "sinal", "aberta"
    stop: Optional[float] = None
    alvo: Optional[float] = None


@dataclass
class OrdemExecucao:
    """Ordem executada pelo motor."""

    ticker: str
    lado: str  # "compra" | "venda"
    quantidade: float
    preco_bruto: float
    preco_execucao: float  # já com slippage
    custo: float  # corretagem+emolumentos (slippage está no preço)
    timestamp: object
    observacoes: str = ""
    strategy_id: Optional[str] = None
    version_id: Optional[str] = None


@dataclass
class ResultadoExecucao:
    """Resultado de uma execução com reconciliação."""

    capital_inicial: float
    caixa_final: float
    posicoes: dict[str, PosicaoPaper]
    ordens: list[OrdemExecucao] = field(default_factory=list)
    custos_total: float = 0.0
    patrimonio_final: float = 0.0
    max_drawdown: float = 0.0
    reconciliado: bool = False
    alertas: list[str] = field(default_factory=list)
    rejeitadas: list[OrdemExecucao] = field(default_factory=list)
    patrimonio_serie: list[float] = field(default_factory=list)  # equity curve incl. capital_inicial
    datas_serie: list[object] = field(default_factory=list)  # datas de patrimonio_serie[1:]
    exposicao_serie: list[float] = field(default_factory=list)  # % de patrimônio em posição por dia
    trade_ledger: list[TradeLedger] = field(default_factory=list)  # ledger de trades (P16)
    strategy_id: Optional[str] = None
    version_id: Optional[str] = None
    turnover: float = 0.0  # notional executado / capital


__all__ = [
    "PosicaoPaper",
    "TradeLedger",
    "OrdemExecucao",
    "ResultadoExecucao",
]
