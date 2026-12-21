"""Statistical Analysis Engine.

Exporta o Data Quality Engine e componentes relacionados.
"""

from core.statistical_engine.data_quality import (
    DataQualityEngine,
    ProblemaQualidade,
    RelatorioQualidade,
    SeveridadeQualidade,
    TipoProblemaQualidade,
)

__all__ = [
    "DataQualityEngine",
    "ProblemaQualidade",
    "RelatorioQualidade",
    "SeveridadeQualidade",
    "TipoProblemaQualidade",
]
