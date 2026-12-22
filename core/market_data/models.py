"""Modelos SQLAlchemy para o Market Data Engine.

Define as tabelas do banco de dados PostgreSQL para:
- ativos (cadastro histórico)
- candles (dados de mercado OHLCV)
- eventos_corporativos (dividendos, desdobramentos, etc.)
- fundamental_dados (balanços, indicadores de valuation)
- indicadores_macro (Selic, IPCA, Dólar, CDI, PIB)
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum as PyEnum
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.types import DECIMAL


class Base(DeclarativeBase):
    """Classe base para todos os modelos SQLAlchemy."""

    pass


class TipoAtivo(str, PyEnum):
    """Tipos de ativos negociados na B3."""

    ORDINARIA = "ON"
    PREFERENCIAL = "PN"
    UNIT = "UNIT"
    ETF = "ETF"
    BDR = "BDR"


class StatusAtivo(str, PyEnum):
    """Status de listagem do ativo."""

    ATIVO = "ativo"
    DESLISTADO = "deslistado"
    INCORPORADO = "incorporado"


class Ativo(Base):
    """Cadastro histórico de ativos.

    Preserva ativos deslistados, incorporados e com alteração de ticker
    para permitir backtesting histórico sem look-ahead bias.
    """

    __tablename__ = "ativos"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    nome: Mapped[str | None] = mapped_column(String(255), nullable=True)
    setor: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    sub_setor: Mapped[str | None] = mapped_column(String(100), nullable=True)
    segmento: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tipo: Mapped[TipoAtivo] = mapped_column(Enum(TipoAtivo), nullable=False)
    data_listagem: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_deslistagem: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[StatusAtivo] = mapped_column(
        Enum(StatusAtivo), default=StatusAtivo.ATIVO, nullable=False
    )
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    origem: Mapped[str] = mapped_column(String(100), default="stub", nullable=False)
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relacionamentos
    candles: Mapped[list["Candle"]] = relationship(
        back_populates="ativo", cascade="all, delete-orphan"
    )
    eventos_corporativos: Mapped[list["EventoCorporativo"]] = relationship(
        back_populates="ativo", cascade="all, delete-orphan"
    )
    fundamental_dados: Mapped[list["FundamentalDados"]] = relationship(
        back_populates="ativo", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_ativos_ticker_status", "ticker", "status"),)

    def __repr__(self) -> str:
        """Representação em string do ativo."""
        return f"<Ativo(ticker={self.ticker}, tipo={self.tipo}, status={self.status})>"


class Candle(Base):
    """Candle (OHLCV) de um ativo."""

    __tablename__ = "candles"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    ativo_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("ativos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    data: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    frequencia: Mapped[str] = mapped_column(String(10), nullable=False, default="1d")
    abertura: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    maxima: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    minima: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    fechamento: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    volume_financeiro: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    qtd_negocios: Mapped[int | None] = mapped_column(Integer, nullable=True)
    volume_financeiro_original: Mapped[Decimal | None] = mapped_column(
        DECIMAL(18, 4), nullable=True
    )
    candle_original_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("candles.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    evento_corporativo_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("eventos_corporativos.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    eventos_aplicados_ids: Mapped[list[str] | None] = mapped_column(
        JSON, nullable=True, default=list
    )
    ajustado: Mapped[bool] = mapped_column(default=False, nullable=False)
    data_referencia: Mapped[date] = mapped_column(Date, nullable=False)
    data_divulgacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_disponibilizacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    origem: Mapped[str] = mapped_column(String(100), default="stub", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    # Relacionamento
    ativo: Mapped["Ativo"] = relationship(back_populates="candles")
    candle_original: Mapped["Candle | None"] = relationship(
        remote_side=[id], foreign_keys=[candle_original_id]
    )
    evento_corporativo: Mapped["EventoCorporativo | None"] = relationship(
        foreign_keys=[evento_corporativo_id]
    )

    __table_args__ = (
        Index("ix_candles_ativo_data", "ativo_id", "data"),
        Index("ix_candles_ticker_data", "ticker", "data"),
        Index("ix_candles_data_referencia", "data_referencia"),
        Index("ix_candles_original", "candle_original_id"),
        Index("ix_candles_evento", "evento_corporativo_id"),
        CheckConstraint("maxima >= minima", name="ck_candles_max_gte_min"),
        CheckConstraint("abertura > 0", name="ck_candles_open_pos"),
        CheckConstraint("fechamento > 0", name="ck_candles_close_pos"),
        CheckConstraint("volume >= 0", name="ck_candles_volume_nonneg"),
    )

    def __repr__(self) -> str:
        """Representação em string do candle."""
        return f"<Candle(ticker={self.ticker}, data={self.data}, fechamento={self.fechamento})>"


class TipoEventoCorporativo(str, PyEnum):
    """Tipos de eventos corporativos."""

    DIVIDENDO = "dividendo"
    JCP = "jcp"  # Juros sobre Capital Próprio
    BONIFICACAO = "bonificacao"
    DESDOBRAMENTO = "desdobramento"
    GRUPAMENTO = "grupamento"
    SUBSCRICAO = "subssecao"
    FUSAO = "fusao"
    INCORPORACAO = "incorporacao"
    ALTERACAO_TICKER = "alteracao_ticker"


class EventoCorporativo(Base):
    """Eventos corporativos com temporalidade point-in-time."""

    __tablename__ = "eventos_corporativos"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    ativo_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("ativos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    tipo: Mapped[TipoEventoCorporativo] = mapped_column(Enum(TipoEventoCorporativo), nullable=False)
    data_declaracao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_ex: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    data_pagamento: Mapped[date | None] = mapped_column(Date, nullable=True)
    valor: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    fator: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    data_referencia: Mapped[date] = mapped_column(Date, nullable=False)
    data_divulgacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_disponibilizacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    origem: Mapped[str] = mapped_column(String(100), default="stub", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    # Relacionamento
    ativo: Mapped["Ativo"] = relationship(back_populates="eventos_corporativos")

    __table_args__ = (
        Index("ix_eventos_ativo_tipo", "ativo_id", "tipo"),
        Index("ix_eventos_data_ex", "data_ex"),
        Index("ix_eventos_data_divulgacao", "data_divulgacao"),
    )

    def __repr__(self) -> str:
        """Representação em string do evento corporativo."""
        return (
            f"<EventoCorporativo(ticker={self.ticker}, tipo={self.tipo}, data_ex={self.data_ex})>"
        )


class FundamentalDados(Base):
    """Dados fundamentalistas (balanços trimestrais e anuais)."""

    __tablename__ = "fundamental_dados"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    ativo_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("ativos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    ticker: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    periodo: Mapped[str] = mapped_column(String(20), nullable=False)  # trimestral, anual
    ano: Mapped[int] = mapped_column(Integer, nullable=False)
    trimestre: Mapped[int | None] = mapped_column(Integer, nullable=True)
    receita: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    lucro: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    ebitda: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    divida: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    patrimonio: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    fluxo_caixa: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    pl: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    pvp: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    ev_ebitda: Mapped[Decimal | None] = mapped_column(DECIMAL(18, 4), nullable=True)
    margem_bruta: Mapped[Decimal | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    margem_liquida: Mapped[Decimal | None] = mapped_column(DECIMAL(10, 4), nullable=True)
    data_referencia: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    data_divulgacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_disponibilizacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    origem: Mapped[str] = mapped_column(String(100), default="stub", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    # Relacionamento
    ativo: Mapped["Ativo"] = relationship(back_populates="fundamental_dados")

    __table_args__ = (
        Index("ix_fundamental_ativo_periodo", "ativo_id", "ano", "trimestre"),
        Index("ix_fundamental_data_referencia", "data_referencia"),
        Index("ix_fundamental_data_divulgacao", "data_divulgacao"),
    )

    def __repr__(self) -> str:
        """Representação em string dos dados fundamentalistas."""
        return (
            f"<FundamentalDados(ticker={self.ticker}, ano={self.ano}, trimestre={self.trimestre})>"
        )


class IndicadorMacro(Base):
    """Indicadores macroeconômicos (Selic, IPCA, Dólar, CDI, PIB)."""

    __tablename__ = "indicadores_macro"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    indicador: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    valor: Mapped[Decimal] = mapped_column(DECIMAL(18, 4), nullable=False)
    data_referencia: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    data_divulgacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_disponibilizacao: Mapped[date | None] = mapped_column(Date, nullable=True)
    data_coleta: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    versao: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    origem: Mapped[str] = mapped_column(String(100), default="stub", nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)

    __table_args__ = (Index("ix_indicadores_ativo_data", "indicador", "data_referencia"),)

    def __repr__(self) -> str:
        """Representação em string do indicador macro."""
        return f"<IndicadorMacro(indicador={self.indicador}, data={self.data_referencia}, valor={self.valor})>"


__all__ = [
    "Base",
    "Ativo",
    "Candle",
    "EventoCorporativo",
    "FundamentalDados",
    "IndicadorMacro",
    "TipoAtivo",
    "StatusAtivo",
    "TipoEventoCorporativo",
]
