"""Modelos do Live Market Data Engine (P12)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class SnapshotLive:
    """Snapshot de mercado ao vivo para um ativo."""

    ticker: str
    timestamp: datetime  # instante do dado (referência)
    abertura: float
    maxima: float
    minima: float
    fechamento: float
    volume: float
    volume_financeiro: float | None = None
    # Metadados de rastreabilidade/PIT
    data_referencia: datetime | None = None  # ponto no tempo do dado (PIT)
    data_divulgacao: datetime | None = None
    data_disponibilizacao: datetime | None = None
    origem: str = "stub"
    eh_sintetico: bool = False  # separação absoluta real vs sintético
    versao: int = 1
    hash_conteudo: str = ""
    observacoes: str = ""


@dataclass
class ResultadoAtualizacao:
    """Resultado de uma atualização de um ativo."""

    ticker: str
    atualizado: bool  # False se deduplicado/rejeitado
    motivo: str = ""
    snapshot: SnapshotLive | None = None


@dataclass
class StatusAtivo:
    """Status consolidado de um ativo ao vivo."""

    ticker: str
    has_snapshot: bool
    versao: int = 0
    ultimo_timestamp: datetime | None = None
    ultimo_fechamento: float | None = None
    gap_dias: int | None = None  # dias desde o atual (se ultrapassou limite)
    outlier: bool = False
    eh_sintetico: bool = False


__all__ = ["SnapshotLive", "ResultadoAtualizacao", "StatusAtivo"]
