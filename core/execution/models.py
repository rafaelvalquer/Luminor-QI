"""Modelos compartilhados de posição e resultado (sem dependências circulares)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PosicaoPaper:
    """Posição aberta (compartilhada por motor de execução e paper trading)."""

    ticker: str
    quantidade: float
    preco_medio: float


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


__all__ = ["PosicaoPaper", "OrdemExecucao", "ResultadoExecucao"]
