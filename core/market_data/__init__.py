"""Market Data: modelos, banco histórico e data quality.

Expõe o schema PostgreSQL, a carga Parquet idempotente e a auditoria de qualidade
para a base histórica real (sem dados sintéticos na base real).
"""

from core.market_data.data_quality import (
    AchadoDQ,
    RelatorioDQ,
    auditar_base,
    relatorio_para_dict,
)
from core.market_data.historical_database import (
    SCHEMA_POSTGRES_SQL,
    ResultadoCarga,
    carregar_parquet,
    criar_schema_postgres,
    sha256_arquivo,
)

__all__ = [
    "AchadoDQ",
    "RelatorioDQ",
    "auditar_base",
    "relatorio_para_dict",
    "SCHEMA_POSTGRES_SQL",
    "ResultadoCarga",
    "carregar_parquet",
    "criar_schema_postgres",
    "sha256_arquivo",
]
