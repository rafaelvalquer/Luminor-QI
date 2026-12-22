"""Persistencia do Knowledge Engine (P9) em PostgreSQL/SQLite via SQLAlchemy.

Fornece helpers baseados em SQLAlchemy para persistir e carregar
registros do Knowledge Engine. Quando nenhuma URL de banco e informada,
usa SQLite em memoria (testes). Aceita qualquer URL SQLAlchemy valida
(ex.: postgresql+psycopg2://user:pass@host:5432/db).
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Optional, cast

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


class StrategyORM(Base):
    __tablename__ = "strategies"
    id = Column(String, primary_key=True)
    nome = Column(String, nullable=False)
    descricao = Column(Text, nullable=False)
    tipo = Column(String, nullable=False)
    ativo = Column(String, nullable=True)
    setor = Column(String, nullable=True)
    criado_em = Column(DateTime, default=datetime.now)
    atualizado_em = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    versao_atual = Column(Integer, default=0)
    ativa = Column(Boolean, default=True)
    estado_homologacao = Column(String, default="PENDENTE")


class StrategyVersionORM(Base):
    __tablename__ = "strategy_versions"
    id = Column(String, primary_key=True)
    strategy_id = Column(String, ForeignKey("strategies.id"), nullable=False)
    versao = Column(Integer, nullable=False)
    parametros = Column(Text, nullable=False)
    regras = Column(Text, nullable=False)
    metricas = Column(Text, nullable=False)
    data_criacao = Column(DateTime, nullable=False)
    origem = Column(String, nullable=False)
    observacoes = Column(Text, default="")
    dados_referencia = Column(Text, nullable=True)


class KnowledgeEntryORM(Base):
    __tablename__ = "knowledge_entries"
    id = Column(String, primary_key=True)
    strategy_id = Column(String, ForeignKey("strategies.id"), nullable=False)
    versao_id = Column(String, nullable=False)
    tipo = Column(String, nullable=False)
    descricao = Column(Text, nullable=False)
    data_registro = Column(DateTime, default=datetime.now)
    origem_dados = Column(String, default="")
    periodo_inicio = Column(DateTime, nullable=True)
    periodo_fim = Column(DateTime, nullable=True)
    observacoes = Column(Text, default="")
    tags = Column(Text, nullable=True)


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


def init_db(db_url: str | None = None) -> dict[str, Any]:
    """Inicializa o engine e a fabrica de sessoes.

    Retorna um dicionario com as chaves ``engine`` e ``session_factory``.
    Se ``db_url`` nao for informado, cria um banco SQLite em memoria (testes).
    """
    url = db_url or "sqlite:///:memory:"

    engine = create_engine(url, echo=False)
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    return {"engine": engine, "session_factory": session_factory}


def _dt_or_none(v: Optional[date | datetime | str]) -> Optional[datetime]:
    """Convert date/datetime/ISO-string to datetime or None."""
    if v is None:
        return None
    if isinstance(v, datetime):
        return v
    if isinstance(v, date):
        return datetime.combine(v, datetime.min.time())
    if isinstance(v, str):
        return datetime.fromisoformat(v)
    return None


def _json_loads(text: Optional[str], default: Any) -> Any:
    if text is None or text == "":
        return default
    return json.loads(text)


def persist_record(session: Session, record: KnowledgeRecordPersisted) -> None:
    """Persist a full record in the given session (upsert)."""
    strategy_data = record.strategy

    existing = (
        session.query(StrategyORM).filter_by(id=strategy_data.strategy_id).first()
    )
    if existing is None:
        existing = StrategyORM(id=strategy_data.strategy_id)
        session.add(existing)
    existing.nome = strategy_data.nome  # type: ignore[assignment]
    existing.descricao = strategy_data.descricao  # type: ignore[assignment]
    existing.tipo = strategy_data.tipo  # type: ignore[assignment]
    existing.ativo = strategy_data.ativo  # type: ignore[assignment]
    existing.setor = strategy_data.setor  # type: ignore[assignment]
    existing.versao_atual = strategy_data.versao_atual  # type: ignore[assignment]
    existing.ativa = strategy_data.ativa  # type: ignore[assignment]
    existing.estado_homologacao = strategy_data.estado_homologacao  # type: ignore[assignment]
    existing.atualizado_em = datetime.now()  # type: ignore[assignment]

    for v in record.versoes:
        existing_v = (
            session.query(StrategyVersionORM).filter_by(id=v.id).first()
        )
        if existing_v is None:
            existing_v = StrategyVersionORM(id=v.id)
            session.add(existing_v)
        existing_v.strategy_id = v.strategy_id  # type: ignore[assignment]
        existing_v.versao = v.versao  # type: ignore[assignment]
        existing_v.parametros = json.dumps(v.parametros, sort_keys=True, default=str)  # type: ignore[assignment]
        existing_v.regras = json.dumps(v.regras, sort_keys=True, default=str)  # type: ignore[assignment]
        existing_v.metricas = json.dumps(v.metricas, sort_keys=True, default=str)  # type: ignore[assignment]
        existing_v.data_criacao = _dt_or_none(v.data_criacao_iso)  # type: ignore[assignment]
        existing_v.origem = v.origem  # type: ignore[assignment]
        existing_v.observacoes = v.observacoes  # type: ignore[assignment]
        existing_v.dados_referencia = (
            json.dumps(v.dados_referencia, sort_keys=True, default=str)  # type: ignore[assignment]
            if v.dados_referencia
            else None
        )

    for e in record.conhecimento:
        existing_e = (
            session.query(KnowledgeEntryORM).filter_by(id=e.id).first()
        )
        if existing_e is None:
            existing_e = KnowledgeEntryORM(id=e.id)
            session.add(existing_e)
        existing_e.strategy_id = e.strategy_id  # type: ignore[assignment]
        existing_e.versao_id = e.versao_id  # type: ignore[assignment]
        existing_e.tipo = e.tipo  # type: ignore[assignment]
        existing_e.descricao = e.descricao  # type: ignore[assignment]
        existing_e.data_registro = _dt_or_none(e.data_registro_iso)  # type: ignore[assignment]
        existing_e.origem_dados = e.origem_dados  # type: ignore[assignment]
        existing_e.periodo_inicio = _dt_or_none(e.periodo_inicio_iso)  # type: ignore[assignment]
        existing_e.periodo_fim = _dt_or_none(e.periodo_fim_iso)  # type: ignore[assignment]
        existing_e.observacoes = e.observacoes  # type: ignore[assignment]
        existing_e.tags = json.dumps(e.tags, sort_keys=True, default=str) if e.tags else None  # type: ignore[assignment]

    session.commit()


def list_records(session: Session) -> list[KnowledgeRecordPersisted]:
    """List all persisted records."""
    strategies = session.query(StrategyORM).all()
    records: list[KnowledgeRecordPersisted] = []

    for s in strategies:
        sa = cast(Any, s)
        versions = (
            session.query(StrategyVersionORM)
            .filter_by(strategy_id=sa.id)
            .order_by(StrategyVersionORM.versao)
            .all()
        )
        entries = session.query(KnowledgeEntryORM).filter_by(strategy_id=sa.id).all()

        strategy_persisted = StrategyPersisted(
            strategy_id=sa.id,
            nome=sa.nome,
            descricao=sa.descricao,
            tipo=sa.tipo,
            ativo=sa.ativo,
            setor=sa.setor,
            criacao_iso=sa.criado_em.isoformat() if sa.criado_em else "",
            atualizado_em_iso=sa.atualizado_em.isoformat() if sa.atualizado_em else "",
            versao_atual=sa.versao_atual,
            ativa=bool(sa.ativa),
            estado_homologacao=sa.estado_homologacao,
        )

        versoes_persisted = [
            StrategyVersionPersisted(
                id=cast(Any, v).id,
                strategy_id=cast(Any, v).strategy_id,
                versao=cast(Any, v).versao,
                parametros=_json_loads(cast(Any, v).parametros, {}),
                regras=_json_loads(cast(Any, v).regras, {}),
                metricas=_json_loads(cast(Any, v).metricas, {}),
                data_criacao_iso=cast(Any, v).data_criacao.isoformat() if cast(Any, v).data_criacao else "",
                origem=cast(Any, v).origem,
                observacoes=cast(Any, v).observacoes,
                dados_referencia=_json_loads(cast(Any, v).dados_referencia, None),
                tags=[],
            )
            for v in versions
        ]

        conhecimento_persisted = [
            KnowledgeEntryPersisted(
                id=cast(Any, e).id,
                strategy_id=cast(Any, e).strategy_id,
                versao_id=cast(Any, e).versao_id,
                tipo=cast(Any, e).tipo,
                descricao=cast(Any, e).descricao,
                data_registro_iso=cast(Any, e).data_registro.isoformat() if cast(Any, e).data_registro else "",
                origem_dados=cast(Any, e).origem_dados,
                periodo_inicio_iso=cast(Any, e).periodo_inicio.isoformat() if cast(Any, e).periodo_inicio else None,
                periodo_fim_iso=cast(Any, e).periodo_fim.isoformat() if cast(Any, e).periodo_fim else None,
                observacoes=cast(Any, e).observacoes,
                tags=_json_loads(cast(Any, e).tags, []),
            )
            for e in entries
        ]

        records.append(
            KnowledgeRecordPersisted(
                strategy=strategy_persisted,
                versoes=versoes_persisted,
                conhecimento=conhecimento_persisted,
            )
        )

    return records


__all__ = [
    "init_db",
    "persist_record",
    "list_records",
    "StrategyPersisted",
    "StrategyVersionPersisted",
    "KnowledgeEntryPersisted",
    "KnowledgeRecordPersisted",
]
