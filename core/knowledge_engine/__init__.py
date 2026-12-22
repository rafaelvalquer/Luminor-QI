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
from core.knowledge_engine.persistence import (
    KnowledgeEntryPersisted,
    KnowledgeRecordPersisted,
    StrategyPersisted,
    StrategyVersionPersisted,
    init_db,
    list_records,
    persist_record,
)

__all__ = [
    "KnowledgeEngine",
    "RegistroResultado",
    "Strategy",
    "StrategyVersion",
    "KnowledgeEntry",
    "StrategyRecord",
    "init_db",
    "persist_record",
    "list_records",
    "KnowledgeRecordPersisted",
    "StrategyPersisted",
    "StrategyVersionPersisted",
    "KnowledgeEntryPersisted",
]
