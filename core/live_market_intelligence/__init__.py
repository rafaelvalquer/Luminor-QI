"""Módulo Live Market Intelligence Engine (P13).

Combina sinais ao vivo (snapshot, tendência/indicadores, volatilidade/risco)
para score e recomendação intrapológica, com explicabilidade e advertência de
que não é ordem de operação real.
"""

from core.live_market_intelligence.engine import (
    calcular_features,
    gerar_painel,
    painel_de_snapshots,
)
from core.live_market_intelligence.models import (
    FeatureLive,
    PainelInteligencia,
    Recomendacao,
)

__all__ = [
    "FeatureLive",
    "PainelInteligencia",
    "Recomendacao",
    "calcular_features",
    "gerar_painel",
    "painel_de_snapshots",
]
