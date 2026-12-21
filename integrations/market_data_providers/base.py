"""Camada de abstração para provedores de dados de mercado.

Define a interface base que todos os provedores de dados devem implementar,
garantindo que o sistema seja agnóstico à fonte de dados e suporte
trocas de provedor sem alterar a lógica de negócio.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, date
from decimal import Decimal
from enum import Enum
from typing import Any


class ProviderType(str, Enum):
    """Tipos de provedores de dados suportados."""
    STUB = "stub"
    EXTERNAL = "external"
    FILE = "file"


class AssetType(str, Enum):
    """Tipos de ativos negociados na B3."""
    STOCK_COMMON = "ON"          # Ação ordinária
    STOCK_PREFERRED = "PN"       # Ação preferencial
    UNIT = "UNIT"                # Unit
    ETF = "ETF"                  # Fundo de índice
    BDR = "BDR"                  # Brazilian Depositary Receipt


class DataFrequency(str, Enum):
    """Frequências de dados suportadas."""
    TICK = "tick"
    ONE_MINUTE = "1m"
    FIVE_MINUTES = "5m"
    FIFTEEN_MINUTES = "15m"
    THIRTY_MINUTES = "30m"
    ONE_HOUR = "1h"
    DAILY = "1d"
    WEEKLY = "1w"
    MONTHLY = "1M"


@dataclass
class TemporalMetadata:
    """Metadados de temporalidade para rastreabilidade point-in-time.

    Todo dado deve conter essas informações para evitar look-ahead bias
    e garantir que dados futuros não sejam usados retrospectivamente.
    """
    data_referencia: date          # Data a que o dado se refere
    data_divulgacao: date | None   # Data de divulgação pública
    data_disponibilizacao: date | None  # Data de disponibilização pelo provedor
    data_coleta: datetime          # Data/hora de coleta pelo sistema
    versao: int                    # Versão do dado (para correções retroativas)
    origem: str                    # Provedor de origem do dado


@dataclass
class Asset:
    """Cadastro de ativo com histórico."""

    id: str | None
    ticker: str
    nome: str | None
    setor: str | None
    sub_setor: str | None
    segmento: str | None
    tipo: AssetType
    data_listagem: date | None
    data_deslistagem: date | None
    ativo: bool = True
    versao: int = 1
    origem: str = "stub"
    data_coleta: datetime | None = None


@dataclass
class Candle:
    """Candle (OHLCV) de um ativo."""

    ativo_id: str | None
    ticker: str
    data: date
    frequencia: DataFrequency
    abertura: Decimal
    maxima: Decimal
    minima: Decimal
    fechamento: Decimal
    volume: int
    volume_financeiro: Decimal
    qtd_negocios: int | None
    temporal: TemporalMetadata


@dataclass
class CorporateAction:
    """Evento corporativo de um ativo."""

    id: str | None
    ativo_id: str | None
    ticker: str
    tipo: str                     # dividendo, jcp, bonificacao, desdobramento, etc.
    data_declaracao: date | None
    data_ex: date | None
    data_pagamento: date | None
    valor: Decimal | None
    fator: Decimal | None         # Fator de ajuste (para desdobramentos, grupamentos)
    temporal: TemporalMetadata


@dataclass
class FundamentalData:
    """Dados fundamentalistas de um ativo."""

    ativo_id: str | None
    ticker: str
    periodo: str                  # trimestral, anual
    ano: int
    trimestre: int | None
    receita: Decimal | None
    lucro: Decimal | None
    ebitda: Decimal | None
    divida: Decimal | None
    patrimonio: Decimal | None
    fluxo_caixa: Decimal | None
    pl: Decimal | None
    pvp: Decimal | None
    ev_ebitda: Decimal | None
    margem_bruta: Decimal | None
    margem_liquida: Decimal | None
    temporal: TemporalMetadata


@dataclass
class EconomicIndicator:
    """Indicador macroeconômico."""

    indicador: str                # selic, ipca, dolar, cdi, pib, etc.
    valor: Decimal
    data_referencia: date
    temporal: TemporalMetadata


@dataclass
class ProviderInfo:
    """Informações sobre o provedor de dados."""

    nome: str
    tipo: ProviderType
    versao: str | None
    ultimo_sync: datetime | None
    atraso_segundos: int | None
    status: str                   # ok, warning, error
    integridade: str              # ok, warning, error


class MarketDataProvider(ABC):
    """Interface abstrata para provedores de dados de mercado.

    Todos os provedores devem herdar desta classe e implementar
    os métodos abstratos. O sistema permanece agnóstico à implementação
    concreta, permitindo troca de provedor sem alterar a lógica de negócio.
    """

    def __init__(self, nome: str, tipo: ProviderType = ProviderType.STUB):
        self.nome = nome
        self.tipo = tipo
        self._ultimo_sync: datetime | None = None
        self._atraso_segundos: int | None = None
        self._status: str = "unknown"
        self._integridade: str = "unknown"

    @abstractmethod
    async def conectar(self) -> bool:
        """Estabelece conexão com o provedor.

        Returns:
            True se a conexão foi estabelecida com sucesso.
        """

    @abstractmethod
    async def desconectar(self) -> bool:
        """Encerra a conexão com o provedor."""

    @abstractmethod
    async def listar_ativos(self) -> list[Asset]:
        """Retorna a lista de ativos disponíveis no provedor."""

    @abstractmethod
    async def obter_candle(
        self,
        ticker: str,
        data: date,
        frequencia: DataFrequency = DataFrequency.DAILY,
    ) -> Candle | None:
        """Obtém um candle específico de um ativo."""

    @abstractmethod
    async def obter_candles(
        self,
        ticker: str,
        data_inicio: date,
        data_fim: date,
        frequencia: DataFrequency = DataFrequency.DAILY,
    ) -> list[Candle]:
        """Obtém uma série de candles de um ativo em um período."""

    @abstractmethod
    async def obter_eventos_corporativos(
        self,
        ticker: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[CorporateAction]:
        """Obtém eventos corporativos de ativos."""

    @abstractmethod
    async def obter_dados_fundamentalistas(
        self,
        ticker: str,
        ano: int,
        trimestre: int | None = None,
    ) -> FundamentalData | None:
        """Obtém dados fundamentalistas de um ativo."""

    @abstractmethod
    async def obter_indicador_macro(
        self,
        indicador: str,
        data_referencia: date,
    ) -> EconomicIndicator | None:
        """Obtém um indicador macroeconômico."""

    @abstractmethod
    async def health_check(self) -> ProviderInfo:
        """Retorna informações de saúde do provedor."""

    @property
    def ultimo_sync(self) -> datetime | None:
        return self._ultimo_sync

    @property
    def atraso_segundos(self) -> int | None:
        return self._atraso_segundos

    @property
    def status(self) -> str:
        return self._status

    @property
    def integridade(self) -> str:
        return self._integridade


__all__ = [
    "ProviderType",
    "AssetType",
    "DataFrequency",
    "TemporalMetadata",
    "Asset",
    "Candle",
    "CorporateAction",
    "FundamentalData",
    "EconomicIndicator",
    "ProviderInfo",
    "MarketDataProvider",
]
