"""Provedor stub (mock) para desenvolvimento e testes.

Este provedor não acessa fontes externas de dados. É usado para
desenvolvimento local, testes de integração e como placeholder
até que um provedor real de dados da B3 seja integrado.
"""

import asyncio
from datetime import date, datetime
from decimal import Decimal

from integrations.market_data_providers.base import (
    Asset,
    AssetType,
    Candle,
    CorporateAction,
    DataFrequency,
    EconomicIndicator,
    FundamentalData,
    MarketDataProvider,
    ProviderInfo,
    ProviderType,
    TemporalMetadata,
)


class StubMarketDataProvider(MarketDataProvider):
    """Provedor stub para desenvolvimento.

    Retorna dados simulados baseado em tickers pré-configurados.
    Não deve ser usado em produção.
    """

    # Tickers de exemplo da B3 para desenvolvimento
    TICKERS_EXEMPLO = [
        ("ITUB4", "Itaú Unibanco PN", AssetType.STOCK_PREFERRED, "Bancos"),
        ("WEGE3", "WEG ON", AssetType.STOCK_COMMON, "Bens Industriais"),
        ("VALE3", "Vale ON", AssetType.STOCK_COMMON, "Mineração"),
        ("PETR4", "Petrobras PN", AssetType.STOCK_PREFERRED, "Petróleo e Gás"),
        ("B3SA3", "B3 ON", AssetType.STOCK_COMMON, "Financeiro"),
        ("ITSA4", "Itaúsa PN", AssetType.STOCK_PREFERRED, "Financeiro"),
        ("BBAS3", "Banco do Brasil ON", AssetType.STOCK_COMMON, "Bancos"),
        ("SUZB3", "Suzano ON", AssetType.STOCK_COMMON, "Papel e Celulose"),
        ("ABEV3", "Ambev ON", AssetType.STOCK_COMMON, "Bebidas"),
        ("RENT3", "Localiza ON", AssetType.STOCK_COMMON, "Serviços"),
    ]

    def __init__(self) -> None:
        """Inicializa o provedor stub."""
        super().__init__(nome="stub", tipo=ProviderType.STUB)
        self._ativo = True
        self._ultimo_sync = datetime.now()

    async def conectar(self) -> bool:
        await asyncio.sleep(0.01)
        self._ativo = True
        self._ultimo_sync = datetime.now()
        self._status = "ok"
        self._integridade = "ok"
        self._atraso_segundos = 0
        return True

    async def desconectar(self) -> bool:
        await asyncio.sleep(0.01)
        self._ativo = False
        self._status = "disconnected"
        return True

    async def listar_ativos(self) -> list[Asset]:
        await asyncio.sleep(0.01)
        ativos = []
        agora = datetime.now()
        for ticker, nome, tipo, setor in self.TICKERS_EXEMPLO:
            ativos.append(
                Asset(
                    id=None,
                    ticker=ticker,
                    nome=nome,
                    setor=setor,
                    sub_setor=None,
                    segmento="Novo Mercado",
                    tipo=tipo,
                    data_listagem=date(2020, 1, 1),
                    data_deslistagem=None,
                    ativo=True,
                    versao=1,
                    origem="stub",
                    data_coleta=agora,
                )
            )
        return ativos

    async def obter_candle(
        self,
        ticker: str,
        data: date,
        frequencia: DataFrequency = DataFrequency.DAILY,
    ) -> Candle | None:
        await asyncio.sleep(0.01)
        # Gera um candle simulado baseado no ticker e data
        preco_base = self._preco_base_para_ticker(ticker)
        variacao = (ord(ticker[0]) % 10) / 100.0
        abertura = Decimal(str(round(preco_base * (1 + variacao), 2)))
        maxima = Decimal(str(round(abertura * Decimal("1.02"), 2)))
        minima = Decimal(str(round(abertura * Decimal("0.98"), 2)))
        fechamento = Decimal(str(round((abertura + maxima + minima) / 3, 2)))
        volume = 1000000
        volume_financeiro = fechamento * volume

        return Candle(
            ativo_id=None,
            ticker=ticker,
            data=data,
            frequencia=frequencia,
            abertura=abertura,
            maxima=maxima,
            minima=minima,
            fechamento=fechamento,
            volume=volume,
            volume_financeiro=volume_financeiro,
            qtd_negocios=5000,
            temporal=TemporalMetadata(
                data_referencia=data,
                data_divulgacao=data,
                data_disponibilizacao=data,
                data_coleta=datetime.now(),
                versao=1,
                origem="stub",
            ),
        )

    async def obter_candles(
        self,
        ticker: str,
        data_inicio: date,
        data_fim: date,
        frequencia: DataFrequency = DataFrequency.DAILY,
    ) -> list[Candle]:
        await asyncio.sleep(0.01)
        candles = []
        # Gera candles para cada dia útil no período (simplificado)
        from datetime import timedelta

        atual = data_inicio
        while atual <= data_fim:
            # Pula fins de semana (simplificado)
            if atual.weekday() < 5:
                candle = await self.obter_candle(ticker, atual, frequencia)
                if candle:
                    candles.append(candle)
            atual += timedelta(days=1)
        return candles

    async def obter_eventos_corporativos(
        self,
        ticker: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
    ) -> list[CorporateAction]:
        await asyncio.sleep(0.01)
        # Retorna lista vazia (stub não tem eventos corporativos reais)
        return []

    async def obter_dados_fundamentalistas(
        self,
        ticker: str,
        ano: int,
        trimestre: int | None = None,
    ) -> FundamentalData | None:
        await asyncio.sleep(0.01)
        # Stub não tem dados fundamentalistas reais
        return None

    async def obter_indicador_macro(
        self,
        indicador: str,
        data_referencia: date,
    ) -> EconomicIndicator | None:
        await asyncio.sleep(0.01)
        # Stub não tem indicadores macroeconômicos reais
        return None

    async def health_check(self) -> ProviderInfo:
        await asyncio.sleep(0.01)
        return ProviderInfo(
            nome=self.nome,
            tipo=self.tipo,
            versao="0.1.0",
            ultimo_sync=self._ultimo_sync,
            atraso_segundos=self._atraso_segundos,
            status=self._status,
            integridade=self._integridade,
        )

    def _preco_base_para_ticker(self, ticker: str) -> float:
        """Retorna um preço base simulado para o ticker."""
        precos = {
            "ITUB4": 28.50,
            "WEGE3": 35.20,
            "VALE3": 65.80,
            "PETR4": 32.10,
            "B3SA3": 12.50,
            "ITSA4": 11.80,
            "BBAS3": 25.40,
            "SUZB3": 42.30,
            "ABEV3": 14.20,
            "RENT3": 28.90,
        }
        return precos.get(ticker, 20.00)


__all__ = ["StubMarketDataProvider"]
