"""Modelos de dados do Portfolio Optimization Engine (P11).

Otimização de carteira (mean-variance/Markowitz, risk parity) e comparação
contra carteiras de referência. Sem dados reais presumidos: opera sobre
matrizes de retornos fornecidas.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Carteira:
    """Carteira com pesos por ativo e métricas calculadas."""

    nome: str
    pesos: dict[str, float]
    # Métricas (calculadas a partir dos retornos)
    retorno_esperado: float = 0.0
    volatilidade: float = 0.0
    sharpe: float = 0.0
    max_drawdown: float = 0.0
    concentracao_herfindahl: float = 0.0
    # Metadados
    metodo: str = ""
    observacoes: str = ""


@dataclass
class ResultadoOtimizacao:
    """Resultado de uma otimização de carteira."""

    carteira: Carteira
    sucesso: bool
    mensagem: str = ""
    # Objetivo/constraint info
    objetivo: float = 0.0
    iteracoes: int = 0


@dataclass
class ComparacaoCarteiras:
    """Comparação de carteiras contra referências."""

    carteiras: dict[str, Carteira] = field(default_factory=dict)
    melhor_sharpe: str | None = None
    menor_volatilidade: str | None = None
    menor_drawdown: str | None = None
    # Veredito por critério (nome -> carteira)
    melhores_por_criterio: dict[str, str] = field(default_factory=dict)


__all__ = ["Carteira", "ResultadoOtimizacao", "ComparacaoCarteiras"]
