"""Modelos do Stock Intelligence Engine (P14)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class ResumoInteligenciaAtivo:
    """Resumo de inteligência individual de um ativo."""

    ticker: str
    timestamp: datetime
    n_obs: int
    ultimo_preco: float | None
    media_movel: float | None
    volatilidade: float | None
    tendencia: str  # alta/baixa/lateral/indeterminado
    # Probabilidade de valorização (de uma série de retornos fornecida, se houver)
    prob_valorizacao: float | None = None
    # Rótulo de contexto de dados (sintético/real) e advertências
    eh_sintetico: bool = True
    resumo: str = ""
    confianca: float = 0.0
    componentes: dict[str, Any] = field(default_factory=dict)
    advertencias: list[str] = field(default_factory=list)
