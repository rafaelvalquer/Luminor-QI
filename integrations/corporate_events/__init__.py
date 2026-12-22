"""Coletores de eventos corporativos (CVM/exportacoes legitimas)."""

from integrations.corporate_events.coletor_eventos import (
    ResultadoColetoresEventos,
    coletar_eventos_de_arquivo,
)

__all__ = ["ResultadoColetoresEventos", "coletar_eventos_de_arquivo"]
