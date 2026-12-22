"""Modelos do Live Market Intelligence Engine (P13)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class Recomendacao(str, Enum):
    """Recomendação intrapológica (simulação, não operação real)."""

    COMPRA = "compra"
    MANTER = "manter"
    VENTILAR = "ventilar"
    LIQUIDAR = "liquidar"
    INDETERMINADO = "indeterminado"


@dataclass
class FeatureLive:
    """Features calculadas a partir de snapshots ao vivo (causais)."""

    ticker: str
    timestamp: datetime
    n_precoes: int
    media_movel: float | None  # SMA dos últimos N fechamentos
    ultimo_preco: float | None
    volatilidade: float | None  # desvio log-retornos
    tendencia: str  # "alta"/"baixa"/lateral"/indeterminado
    eh_sintetico: bool


@dataclass
class PainelInteligencia:
    """Painel de inteligência para um ativo ao vivo."""

    ticker: str
    timestamp: datetime
    score: float  # em [-1, 1]
    recomendacao: Recomendacao
    confianca: float  # em [0, 1]
    componentes: dict[str, float] = field(default_factory=dict)  # tendencia, risco, etc.
    observacoes: str = ""
    advertencia: str = "Simulação baseada em dados disponíveis; não é ordem de operação real."
