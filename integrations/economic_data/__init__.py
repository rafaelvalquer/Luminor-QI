"""Coletores economicos (BCB/SGS, IBGE/SIDRA) a partir de arquivos locais."""

from integrations.economic_data.collectors import (
    ResultadoColetorEconomico,
    coletar_bcb_sgs,
    coletar_ibge_sidra,
)

__all__ = [
    "ResultadoColetorEconomico",
    "coletar_bcb_sgs",
    "coletar_ibge_sidra",
]
