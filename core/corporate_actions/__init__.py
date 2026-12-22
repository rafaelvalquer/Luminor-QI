"""Proventos e preços ajustados (V5)."""

from core.corporate_actions.proventos import (
    Evento,
    aplicar_eventos,
    detectar_dupla_contabilizacao,
    retorno_total,
    serie_ajustada,
)

__all__ = [
    "Evento",
    "aplicar_eventos",
    "detectar_dupla_contabilizacao",
    "retorno_total",
    "serie_ajustada",
]
