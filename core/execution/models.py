"""Modelos compartilhados de posição (sem dependências circulares)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PosicaoPaper:
    """Posição aberta (compartilhada por motor de execução e paper trading)."""

    ticker: str
    quantidade: float
    preco_medio: float


__all__ = ["PosicaoPaper"]
