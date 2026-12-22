"""Módulo Live Market Data Engine (P12).

Recebimento confiável e atualização consistente de dados ao vivo, com
idempotência, PIT, detecção de gap/outlier e separação real/sintético.
"""

from core.live_market.engine import (
    FonteDados,
    FonteStubSynthetica,
    LiveMarketEngine,
    _hash_snapshot,
)
from core.live_market.models import ResultadoAtualizacao, SnapshotLive, StatusAtivo

__all__ = [
    "SnapshotLive",
    "ResultadoAtualizacao",
    "StatusAtivo",
    "FonteDados",
    "FonteStubSynthetica",
    "LiveMarketEngine",
    "_hash_snapshot",
]
