"""Importação histórica de dados (A3).

Camada bruta → normalizada → ajustada. Inclui manifestos, checksums
e um importador sintético para testes técnicos (não representa dados reais).
"""

from integrations.data_ingestion.manifest import (
    ManifestoImportacao,
    calcular_sha256,
    carregar_manifesto,
    salvar_manifesto,
)

__all__ = [
    "ManifestoImportacao",
    "calcular_sha256",
    "carregar_manifesto",
    "salvar_manifesto",
]
