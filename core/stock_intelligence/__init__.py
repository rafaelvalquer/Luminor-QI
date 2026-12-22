"""Módulo Stock Intelligence Engine (P14).

Inteligência individual por ativo: consolida features causais e, opcionalmente,
probabilidade de valorização, em um resumo explicativo com confiança e
separação real/sintético.
"""

from core.stock_intelligence.engine import construir_resumo
from core.stock_intelligence.models import ResumoInteligenciaAtivo

__all__ = ["ResumoInteligenciaAtivo", "construir_resumo"]
