"""Repositórios de acesso a dados para o Market Data Engine.

Fornece operações CRUD para entidades de dados de mercado usando SQLAlchemy.
Suporta operações point-in-time com controle de versão e temporalidade.
"""

from datetime import date, datetime

from sqlalchemy import and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.market_data.models import (
    Ativo,
    Candle,
    EventoCorporativo,
    FundamentalDados,
    IndicadorMacro,
    StatusAtivo,
    TipoEventoCorporativo,
)


class AtivoRepository:
    """Repositório para cadastro histórico de ativos."""

    def __init__(self, session: AsyncSession):
        """Inicializa o repositório de ativos."""
        self.session = session

    async def criar(self, ativo: Ativo) -> Ativo:
        """Insere um novo ativo no cadastro."""
        self.session.add(ativo)
        await self.session.flush()
        await self.session.refresh(ativo)
        return ativo

    async def obter_por_ticker(self, ticker: str, apenas_ativos: bool = True) -> Ativo | None:
        """Obtém ativo por ticker.

        Args:
            ticker: Código do ativo.
            apenas_ativos: Se True, retorna apenas ativos com status ATIVO.

        """
        stmt = select(Ativo).where(Ativo.ticker == ticker)
        if apenas_ativos:
            stmt = stmt.where(Ativo.status == StatusAtivo.ATIVO)
        stmt = stmt.order_by(Ativo.data_listagem.desc())
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def obter_por_id(self, ativo_id: str) -> Ativo | None:
        """Obtém ativo por ID."""
        result = await self.session.execute(select(Ativo).where(Ativo.id == ativo_id))
        return result.scalars().first()

    async def listar_todos(self, apenas_ativos: bool = True) -> list[Ativo]:
        """Lista todos os ativos cadastrados."""
        stmt = select(Ativo)
        if apenas_ativos:
            stmt = stmt.where(Ativo.status == StatusAtivo.ATIVO)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def deslistar(self, ativo_id: str, data_deslistagem: date) -> Ativo | None:
        """Marca um ativo como deslistado."""
        ativo = await self.obter_por_id(ativo_id)
        if ativo:
            ativo.status = StatusAtivo.DESLISTADO
            ativo.data_deslistagem = data_deslistagem
            ativo.versao += 1
            ativo.atualizado_em = datetime.now()
            await self.session.flush()
            await self.session.refresh(ativo)
        return ativo

    async def incorporar(self, ativo_id: str, data_incorporacao: date) -> Ativo | None:
        """Marca um ativo como incorporado."""
        ativo = await self.obter_por_id(ativo_id)
        if ativo:
            ativo.status = StatusAtivo.INCORPORADO
            ativo.data_deslistagem = data_incorporacao
            ativo.versao += 1
            ativo.atualizado_em = datetime.now()
            await self.session.flush()
            await self.session.refresh(ativo)
        return ativo

    async def obter_todas_versoes_por_ticker(self, ticker: str) -> list[Ativo]:
        """Obtém todas as versões históricas de um ativo por ticker.

        Retorna ativos ativos, deslistados e incorporados, permitindo
        consultas point-in-time no cadastro histórico.
        """
        stmt = select(Ativo).where(Ativo.ticker == ticker)
        stmt = stmt.order_by(Ativo.data_listagem.asc(), Ativo.versao.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def obter_ativo_na_data(self, ticker: str, data: date) -> Ativo | None:
        """Obtém o ativo vigente em uma data específica (point-in-time).

        Retorna o ativo cuja data de listagem é <= data e cuja data de
        deslistagem é None ou > data. Se houver múltiplas versões,
        retorna a de maior versão.
        """
        stmt = (
            select(Ativo)
            .where(
                and_(
                    Ativo.ticker == ticker,
                    Ativo.data_listagem <= data,
                )
            )
            .where((Ativo.data_deslistagem.is_(None)) | (Ativo.data_deslistagem > data))
        )
        stmt = stmt.order_by(Ativo.versao.desc())
        result = await self.session.execute(stmt)
        return result.scalars().first()


class CandleRepository:
    """Repositório para dados de candles (OHLCV)."""

    def __init__(self, session: AsyncSession):
        """Inicializa o repositório de candles."""
        self.session = session

    async def criar(self, candle: Candle) -> Candle:
        """Insere um novo candle."""
        self.session.add(candle)
        await self.session.flush()
        await self.session.refresh(candle)
        return candle

    async def criar_lote(self, candles: list[Candle]) -> list[Candle]:
        """Insere múltiplos candles em lote."""
        self.session.add_all(candles)
        await self.session.flush()
        for candle in candles:
            await self.session.refresh(candle)
        return candles

    async def obter_por_ativo_e_data(self, ativo_id: str, data: date) -> Candle | None:
        """Obtém um candle específico por ativo e data."""
        result = await self.session.execute(
            select(Candle).where(and_(Candle.ativo_id == ativo_id, Candle.data == data))
        )
        return result.scalars().first()

    async def obter_serie(
        self,
        ativo_id: str,
        data_inicio: date,
        data_fim: date,
    ) -> list[Candle]:
        """Obtém a série de candles de um ativo em um período."""
        result = await self.session.execute(
            select(Candle)
            .where(
                and_(
                    Candle.ativo_id == ativo_id,
                    Candle.data >= data_inicio,
                    Candle.data <= data_fim,
                )
            )
            .order_by(Candle.data.asc())
        )
        return list(result.scalars().all())

    async def obter_por_ticker_e_data(self, ticker: str, data: date) -> Candle | None:
        """Obtém candle por ticker e data."""
        result = await self.session.execute(
            select(Candle).where(and_(Candle.ticker == ticker, Candle.data == data))
        )
        return result.scalars().first()

    async def obter_serie_por_ticker(
        self, ticker: str, data_inicio: date, data_fim: date
    ) -> list[Candle]:
        """Obtém série de candles por ticker e período."""
        result = await self.session.execute(
            select(Candle)
            .where(
                and_(
                    Candle.ticker == ticker,
                    Candle.data >= data_inicio,
                    Candle.data <= data_fim,
                )
            )
            .order_by(Candle.data.asc())
        )
        return list(result.scalars().all())

    async def remover_por_ativo_e_periodo(
        self, ativo_id: str, data_inicio: date, data_fim: date
    ) -> int:
        """Remove candles de um ativo em um período (para correção de dados)."""
        stmt = delete(Candle).where(
            and_(
                Candle.ativo_id == ativo_id,
                Candle.data >= data_inicio,
                Candle.data <= data_fim,
            )
        )
        result = await self.session.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]

    async def criar_ajustado(
        self,
        candle: Candle,
        candle_original_id: str | None = None,
        evento_corporativo_id: str | None = None,
    ) -> Candle:
        """Insere um candle ajustado preservando o original.

        O candle original NÃO é modificado. O candle ajustado recebe
        referências para o original e para o evento que causou o ajuste.
        """
        candle.candle_original_id = candle_original_id
        candle.evento_corporativo_id = evento_corporativo_id
        candle.ajustado = True
        candle.origem = "ajustado"
        candle.versao = (candle.versao or 1) + 1
        self.session.add(candle)
        await self.session.flush()
        await self.session.refresh(candle)
        return candle

    async def obter_ajustados_por_ativo(self, ativo_id: str) -> list[Candle]:
        """Obtém todos os candles ajustados de um ativo."""
        result = await self.session.execute(
            select(Candle).where(
                and_(
                    Candle.ativo_id == ativo_id,
                    Candle.ajustado == True,  # noqa: E712
                )
            )
        )
        return list(result.scalars().all())

    async def obter_originais_por_ativo(self, ativo_id: str) -> list[Candle]:
        """Obtém apenas candles originais (não ajustados) de um ativo."""
        result = await self.session.execute(
            select(Candle).where(
                and_(
                    Candle.ativo_id == ativo_id,
                    Candle.ajustado == False,  # noqa: E712
                )
            )
        )
        return list(result.scalars().all())


class EventoCorporativoRepository:
    """Repositório para eventos corporativos."""

    def __init__(self, session: AsyncSession):
        """Inicializa o repositório de eventos corporativos."""
        self.session = session

    async def criar(self, evento: EventoCorporativo) -> EventoCorporativo:
        """Insere um novo evento corporativo."""
        self.session.add(evento)
        await self.session.flush()
        await self.session.refresh(evento)
        return evento

    async def criar_lote(self, eventos: list[EventoCorporativo]) -> list[EventoCorporativo]:
        """Insere múltiplos eventos em lote."""
        self.session.add_all(eventos)
        await self.session.flush()
        for evento in eventos:
            await self.session.refresh(evento)
        return eventos

    async def obter_por_ativo(self, ativo_id: str) -> list[EventoCorporativo]:
        """Obtém todos os eventos corporativos de um ativo."""
        result = await self.session.execute(
            select(EventoCorporativo)
            .where(EventoCorporativo.ativo_id == ativo_id)
            .order_by(EventoCorporativo.data_ex.asc())
        )
        return list(result.scalars().all())

    async def obter_por_periodo(
        self,
        data_inicio: date | None = None,
        data_fim: date | None = None,
        tipo: TipoEventoCorporativo | None = None,
    ) -> list[EventoCorporativo]:
        """Obtém eventos corporativos por período e tipo."""
        stmt = select(EventoCorporativo)
        conditions = []
        if data_inicio:
            conditions.append(EventoCorporativo.data_ex >= data_inicio)
        if data_fim:
            conditions.append(EventoCorporativo.data_ex <= data_fim)
        if tipo:
            conditions.append(EventoCorporativo.tipo == tipo)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(EventoCorporativo.data_ex.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def obter_ativos_afetados(self, data: date) -> list[EventoCorporativo]:
        """Obtém eventos com data_ex em uma data específica."""
        result = await self.session.execute(
            select(EventoCorporativo).where(EventoCorporativo.data_ex == data)
        )
        return list(result.scalars().all())


class FundamentalDadosRepository:
    """Repositório para dados fundamentalistas."""

    def __init__(self, session: AsyncSession):
        """Inicializa o repositório de dados fundamentalistas."""
        self.session = session

    async def criar(self, dados: FundamentalDados) -> FundamentalDados:
        """Insere novos dados fundamentalistas."""
        self.session.add(dados)
        await self.session.flush()
        await self.session.refresh(dados)
        return dados

    async def obter_por_ativo_e_periodo(
        self,
        ativo_id: str,
        ano: int,
        trimestre: int | None = None,
    ) -> FundamentalDados | None:
        """Obtém dados fundamentalistas por ativo e período."""
        stmt = select(FundamentalDados).where(
            and_(
                FundamentalDados.ativo_id == ativo_id,
                FundamentalDados.ano == ano,
            )
        )
        if trimestre is not None:
            stmt = stmt.where(FundamentalDados.trimestre == trimestre)
        else:
            stmt = stmt.where(FundamentalDados.trimestre.is_(None))
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def listar_por_ativo(self, ativo_id: str) -> list[FundamentalDados]:
        """Lista todos os dados fundamentalistas de um ativo."""
        result = await self.session.execute(
            select(FundamentalDados)
            .where(FundamentalDados.ativo_id == ativo_id)
            .order_by(FundamentalDados.ano.desc(), FundamentalDados.trimestre.desc())
        )
        return list(result.scalars().all())


class IndicadorMacroRepository:
    """Repositório para indicadores macroeconômicos."""

    def __init__(self, session: AsyncSession):
        """Inicializa o repositório de indicadores macro."""
        self.session = session

    async def criar(self, indicador: IndicadorMacro) -> IndicadorMacro:
        """Insere um novo indicador macroeconômico."""
        self.session.add(indicador)
        await self.session.flush()
        await self.session.refresh(indicador)
        return indicador

    async def obter_por_indicador_e_data(
        self, indicador: str, data_referencia: date
    ) -> IndicadorMacro | None:
        """Obtém um indicador macroeconômico por nome e data."""
        result = await self.session.execute(
            select(IndicadorMacro).where(
                and_(
                    IndicadorMacro.indicador == indicador,
                    IndicadorMacro.data_referencia == data_referencia,
                )
            )
        )
        return result.scalars().first()

    async def listar_por_indicador(
        self,
        indicador: str,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[IndicadorMacro]:
        """Lista indicadores macroeconômicos por nome em um período."""
        stmt = select(IndicadorMacro).where(IndicadorMacro.indicador == indicador)
        conditions = []
        if data_inicio:
            conditions.append(IndicadorMacro.data_referencia >= data_inicio)
        if data_fim:
            conditions.append(IndicadorMacro.data_referencia <= data_fim)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(IndicadorMacro.data_referencia.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())


__all__ = [
    "AtivoRepository",
    "CandleRepository",
    "EventoCorporativoRepository",
    "FundamentalDadosRepository",
    "IndicadorMacroRepository",
]
