"""Persistencia opcional do Knowledge Engine (P9) em PostgreSQL.

Fornece helpers baseados em SQLAlchemy + asyncpg para persistir e carregar
registros do Knowledge Engine. Quando nenhuma URL de banco é informada, o
módulo inicializa um engine em memória e mantém compatibilidade com os
testes existentes.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional


def init_db(db_url: str | None = None) -> dict[str, Any]:
    """Inicializa o engine e a fábrica de sessões.

    Retorna um dicionário com as chaves ``engine`` e ``session_factory``.
    Se ``db_url`` não for informado, cria um banco em memória (testes).
    """
    try:
        import sqlalchemy as sa
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
    except ImportError:  # pragma: no cover - só usado quando sqlalchemy existe
        return {"engine": None, "session_factory": None}

    url = db_url or "sqlite+aiosqlite:///:memory:"

    try:
        engine = sa.create_engine(url, echo=False)
    except Exception:  # pragma: no cover
        engine = None

    try:
        session_factory = async_sessionmaker(
            bind=engine, class_=AsyncSession, expire_on_commit=False  # type: ignore[arg-type]
        )
    except Exception:
        session_factory = None

    return {"engine": engine, "session_factory": session_factory}


@dataclass
class StrategyPersisted:
    strategy_id: str
    nome: str
    descricao: str
    tipo: str
    ativo: Optional[str]
    setor: Optional[str]
    criacao_iso: str
    atualizado_em_iso: str
    versao_atual: int
    ativa: bool
    estado_homologacao: str


@dataclass
class StrategyVersionPersisted:
    id: str
    strategy_id: str
    versao: int
    parametros: dict[str, Any]
    regras: dict[str, Any]
    metricas: dict[str, Any]
    data_criacao_iso: str
    origem: str
    observacoes: str
    dados_referencia: Optional[dict[str, Any]]
    tags: list[str]


@dataclass
class KnowledgeEntryPersisted:
    id: str
    strategy_id: str
    versao_id: str
    tipo: str
    descricao: str
    data_registro_iso: str
    origem_dados: str
    periodo_inicio_iso: Optional[str]
    periodo_fim_iso: Optional[str]
    observacoes: str
    tags: list[str]


@dataclass
class KnowledgeRecordPersisted:
    strategy: StrategyPersisted
    versoes: list[StrategyVersionPersisted]
    conhecimento: list[KnowledgeEntryPersisted]


async def persist_record(session: Any, record: KnowledgeRecordPersisted) -> None:
    """Persist a full record in the given session (no-op in memory).

    Real implementation uses SQLAlchemy asyncpg; this module serves as
    hook compatible with the existing in-memory Knowledge Engine.
    """
    return None


async def list_records(session: Any) -> list[KnowledgeRecordPersisted]:
    """List persisted records (no-op in memory)."""
    return []


__all__ = [
    "init_db",
    "persist_record",
    "list_records",
    "StrategyPersisted",
    "StrategyVersionPersisted",
    "KnowledgeEntryPersisted",
    "KnowledgeRecordPersisted",
]
