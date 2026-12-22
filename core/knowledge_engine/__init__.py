"""Módulo Knowledge Engine (P9).

Base de conhecimento de estratégias com registro, versionamento e
rastreabilidade completa. Seguindo o princípio point-in-time.
"""

from core.knowledge_engine.engine import KnowledgeEngine, RegistroResultado
from core.knowledge_engine.models import (
    KnowledgeEntry,
    Strategy,
    StrategyRecord,
    StrategyVersion,
)

__all__ = [
    "KnowledgeEngine",
    "RegistroResultado",
    "Strategy",
    "StrategyVersion",
    "KnowledgeEntry",
    "StrategyRecord",
]
