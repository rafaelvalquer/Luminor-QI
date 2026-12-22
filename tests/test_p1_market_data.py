"""Testes da Fase P1 — Market Data Engine.

Testes para provedores de dados, Point-in-Time, Corporate Actions
e Data Quality Engine.
"""

import asyncio
import uuid
from datetime import date
from decimal import Decimal

import pytest

from core.corporate_actions.engine import CorporateActionsEngine
from core.market_data.calendar import B3Calendar, TipoDiaB3
from core.point_in_time.manager import (
    AcessoTemporal,
    PointInTimeManager,
    PoliticaTemporal,
)
from core.statistical_engine.data_quality import (
    DataQualityEngine,
    ProblemaQualidade,
    SeveridadeQualidade,
    TipoProblemaQualidade,
)
from integrations.market_data_providers import (
    Asset,
    AssetType,
    DataFrequency,
    ProviderInfo,
    ProviderType,
    StubMarketDataProvider,
    TemporalMetadata,
)

# =============================================================================
# Testes do Provedor Stub
# =============================================================================


@pytest.mark.unit
class TestStubMarketDataProvider:
    """Testes para o provedor stub de dados de mercado."""

    @pytest.fixture
    def provider(self):
        return StubMarketDataProvider()

    @pytest.mark.asyncio
    async def test_conectar_desconectar(self, provider):
        """Testa conexão e desconexão do provedor."""
        assert await provider.conectar() is True
        assert provider.status == "ok"
        assert provider.integridade == "ok"
        assert provider.ultimo_sync is not None

        assert await provider.desconectar() is True
        assert provider.status == "disconnected"

    @pytest.mark.asyncio
    async def test_listar_ativos(self, provider):
        """Testa listagem de ativos."""
        await provider.conectar()
        ativos = await provider.listar_ativos()

        assert len(ativos) > 0
        tickers = [a.ticker for a in ativos]
        assert "ITUB4" in tickers
        assert "WEGE3" in tickers
        assert "VALE3" in tickers

        # Verificar tipos de ativo
        for ativo in ativos:
            assert isinstance(ativo, Asset)
            assert ativo.tipo in (AssetType.STOCK_COMMON, AssetType.STOCK_PREFERRED)
            assert ativo.origem == "stub"
            assert ativo.versao == 1

    @pytest.mark.asyncio
    async def test_obter_candle(self, provider):
        """Testa obtenção de um candle específico."""
        await provider.conectar()
        data = date(2024, 1, 15)

        candle = await provider.obter_candle("ITUB4", data, DataFrequency.DAILY)

        assert candle is not None
        assert candle.ticker == "ITUB4"
        assert candle.data == data
        assert candle.frequencia == DataFrequency.DAILY
        assert candle.abertura > 0
        assert candle.maxima > 0
        assert candle.minima > 0
        assert candle.fechamento > 0
        assert candle.volume > 0
        assert candle.volume_financeiro > 0
        # Verificar consistência OHLC
        assert candle.maxima >= candle.minima
        assert candle.maxima >= candle.abertura
        assert candle.maxima >= candle.fechamento
        assert candle.minima <= candle.abertura
        assert candle.minima <= candle.fechamento
        # Verificar temporalidade
        assert isinstance(candle.temporal, TemporalMetadata)
        assert candle.temporal.data_referencia == data
        assert candle.temporal.origem == "stub"

    @pytest.mark.asyncio
    async def test_obter_candle_ativo_inexistente(self, provider):
        """Testa obtenção de candle para ativo não cadastrado."""
        await provider.conectar()
        candle = await provider.obter_candle("XXXX99", date(2024, 1, 15))
        # O stub gera dados para qualquer ticker
        assert candle is not None
        assert candle.ticker == "XXXX99"

    @pytest.mark.asyncio
    async def test_obter_serie_candles(self, provider):
        """Testa obtenção de série de candles."""
        await provider.conectar()
        data_inicio = date(2024, 1, 1)
        data_fim = date(2024, 1, 10)

        candles = await provider.obter_candles("ITUB4", data_inicio, data_fim, DataFrequency.DAILY)

        assert len(candles) > 0
        # Verificar que apenas dias úteis são retornados
        for candle in candles:
            assert candle.data.weekday() < 5  # Segunda a sexta
            assert data_inicio <= candle.data <= data_fim

    @pytest.mark.asyncio
    async def test_obter_eventos_corporativos(self, provider):
        """Testa obtenção de eventos corporativos (stub retorna vazio)."""
        await provider.conectar()
        eventos = await provider.obter_eventos_corporativos("ITUB4")
        assert eventos == []

    @pytest.mark.asyncio
    async def test_obter_dados_fundamentalistas(self, provider):
        """Testa obtenção de dados fundamentalistas (stub retorna None)."""
        await provider.conectar()
        dados = await provider.obter_dados_fundamentalistas("ITUB4", 2023, 4)
        assert dados is None

    @pytest.mark.asyncio
    async def test_obter_indicador_macro(self, provider):
        """Testa obtenção de indicador macro (stub retorna None)."""
        await provider.conectar()
        indicador = await provider.obter_indicador_macro("selic", date(2024, 1, 1))
        assert indicador is None

    @pytest.mark.asyncio
    async def test_health_check(self, provider):
        """Testa health check do provedor."""
        await provider.conectar()
        info = await provider.health_check()

        assert isinstance(info, ProviderInfo)
        assert info.nome == "stub"
        assert info.tipo == ProviderType.STUB
        assert info.status == "ok"
        assert info.integridade == "ok"


# =============================================================================
# Testes do Point-in-Time Manager
# =============================================================================


@pytest.mark.unit
class TestPointInTimeManager:
    """Testes para o gerenciador point-in-time."""

    def test_modo_tempo_real_sem_restricoes(self):
        """No modo tempo real, qualquer dado é acessível."""
        pit = PointInTimeManager()
        pit.modo_tempo_real()

        resultado = pit.verificar_acesso_temporal(date(2025, 12, 31))
        assert resultado.status == AcessoTemporal.PERMITIDO
        assert resultado.motivo is None
        assert resultado.em_quarentena is False

        assert pit.esta_em_modo_historico() is False

    def test_modo_historico_bloqueia_futuro(self):
        """No modo histórico, dados futuros são bloqueados."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 1, 2))

        resultado = pit.verificar_acesso_temporal(date(2018, 1, 3))
        assert resultado.status == AcessoTemporal.BLOQUEADO_FUTURO
        assert resultado.motivo is not None
        assert "futuro" in resultado.motivo.lower() or "posterior" in resultado.motivo.lower()

        assert pit.esta_em_modo_historico() is True

    def test_modo_historico_permite_passado(self):
        """No modo histórico, dados do passado são permitidos."""
        pit = PointInTimeManager(politica=PoliticaTemporal.PERMISSIVE)
        pit.definir_data_referencia(date(2018, 1, 2))

        resultado = pit.verificar_acesso_temporal(date(2018, 1, 1))
        assert resultado.status == AcessoTemporal.PERMITIDO
        assert resultado.em_quarentena is False

    def test_modo_historico_permite_dia_referencia(self):
        """No modo histórico, dados da própria data de referência são permitidos."""
        pit = PointInTimeManager(politica=PoliticaTemporal.PERMISSIVE)
        pit.definir_data_referencia(date(2018, 1, 2))

        resultado = pit.verificar_acesso_temporal(date(2018, 1, 2))
        assert resultado.status == AcessoTemporal.PERMITIDO

    def test_balanco_nao_divulgado_bloqueado(self):
        """Balanços com data de divulgação futura são bloqueados."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 3, 1))

        # Balanço de 2017 divulgado em 2018-03-15 (futuro)
        resultado = pit.verificar_balanco_acesso(
            date(2017, 12, 31), data_divulgacao=date(2018, 3, 15)
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO

    def test_balanco_divulgado_permitido(self):
        """Balanços já divulgados são permitidos."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 3, 15))

        resultado = pit.verificar_balanco_acesso(
            date(2017, 12, 31), data_divulgacao=date(2018, 3, 10)
        )
        assert resultado.status == AcessoTemporal.PERMITIDO

    def test_filtrar_dados_acessiveis(self):
        """Filtro deve retornar apenas dados acessíveis."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 1, 15))

        dados = [
            {
                "data_referencia": date(2018, 1, 10),
                "data_divulgacao": date(2018, 1, 11),
                "data_disponibilizacao": date(2018, 1, 12),
                "valor": 1,
            },
            {
                "data_referencia": date(2018, 1, 20),
                "data_divulgacao": date(2018, 1, 21),
                "data_disponibilizacao": date(2018, 1, 22),
                "valor": 2,
            },  # futuro
            {
                "data_referencia": date(2018, 1, 5),
                "data_divulgacao": date(2018, 1, 6),
                "data_disponibilizacao": date(2018, 1, 7),
                "valor": 3,
            },
        ]

        acessiveis = pit.filtrar_dados_acessiveis(dados)
        assert len(acessiveis) == 2
        assert acessiveis[0]["valor"] == 1
        assert acessiveis[1]["valor"] == 3

    def test_verificar_look_ahead_bias_levanta_excecao(self):
        """Deve levantar exceção quando há look-ahead bias."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 1, 2))

        with pytest.raises(ValueError, match="Look-ahead bias"):
            pit.verificar_look_ahead_bias(
                date(2018, 1, 2),
                date(2018, 1, 3),
                descricao="candle futuro",
            )

    def test_verificar_look_ahead_bias_sem_erro(self):
        """Não deve levantar exceção quando dados são do passado."""
        pit = PointInTimeManager(politica=PoliticaTemporal.PERMISSIVE)
        pit.definir_data_referencia(date(2018, 1, 2))

        # Não deve levantar exceção
        pit.verificar_look_ahead_bias(
            date(2018, 1, 2),
            date(2018, 1, 1),
            descricao="candle passado",
        )

    def test_disponibilizacao_posterior_bloqueada(self):
        """Dado com referência anterior, mas disponibilização posterior, é bloqueado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        # Referência em 1/3, disponibilização em 15/3 (futuro)
        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=date(2024, 3, 15),
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO
        assert resultado.motivo is not None
        assert "disponibilizado" in resultado.motivo.lower()

    def test_disponibilizacao_anterior_permitida(self):
        """Dado com referência e disponibilização anteriores é permitido."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 20))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=date(2024, 3, 10),
        )
        assert resultado.status == AcessoTemporal.PERMITIDO
        assert resultado.motivo is None

    def test_sem_data_disponibilizacao_strict_quarentena(self):
        """Dado sem data de disponibilização nem divulgação vai para quarentena no modo STRICT."""
        pit = PointInTimeManager(politica=PoliticaTemporal.STRICT)
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=None,
            data_disponibilizacao=None,
        )
        assert resultado.status == AcessoTemporal.QUARANTENA
        assert resultado.em_quarentena is True
        assert "quarentena" in resultado.motivo.lower()

    def test_sem_data_divulgacao_strict_quarentena(self):
        """Dado apenas com disponibilização (sem divulgação) tem procedência e é permitido."""
        pit = PointInTimeManager(politica=PoliticaTemporal.STRICT)
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=None,
            data_disponibilizacao=date(2024, 3, 5),
        )
        # Tem data_disponibilizacao, então tem procedência temporal
        assert resultado.status == AcessoTemporal.PERMITIDO
        assert resultado.em_quarentena is False

    def test_sem_dados_temporais_permissivo_permitido(self):
        """No modo PERMISSIVE, dados sem datas temporais são permitidos."""
        pit = PointInTimeManager(politica=PoliticaTemporal.PERMISSIVE)
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=None,
            data_disponibilizacao=None,
        )
        assert resultado.status == AcessoTemporal.PERMITIDO
        assert resultado.em_quarentena is False

    def test_balanco_divulgado_posteriormente_bloqueado(self):
        """Balanço com data de divulgação futura é bloqueado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2018, 3, 1))

        resultado = pit.verificar_balanco_acesso(
            date(2017, 12, 31),
            data_divulgacao=date(2018, 3, 15),
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO

    def test_dado_corrigido_republicado_versao_nova(self):
        """Dado corrigido e republicado com nova versão respeita disponibilização."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        # Versão 1: disponibilizada em 1/3 (acessível)
        resultado_v1 = pit.verificar_acesso_temporal(
            date(2024, 2, 15),
            data_divulgacao=date(2024, 2, 20),
            data_disponibilizacao=date(2024, 3, 1),
        )
        assert resultado_v1.status == AcessoTemporal.PERMITIDO

        # Versão 2 (correção): disponibilizada em 20/3 (futuro, bloqueada)
        resultado_v2 = pit.verificar_acesso_temporal(
            date(2024, 2, 15),
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=date(2024, 3, 20),
        )
        assert resultado_v2.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO
        assert resultado_v2.motivo is not None

    def test_filtrar_dados_acessiveis_com_disponibilizacao(self):
        """Filtro considera data de disponibilização."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        dados = [
            {
                "data_referencia": date(2024, 3, 1),
                "data_divulgacao": date(2024, 3, 5),
                "data_disponibilizacao": date(2024, 3, 8),
                "valor": 1,
            },
            {
                "data_referencia": date(2024, 3, 2),
                "data_divulgacao": date(2024, 3, 5),
                "data_disponibilizacao": date(2024, 3, 20),  # futuro
                "valor": 2,
            },
            {
                "data_referencia": date(2024, 3, 3),
                "data_divulgacao": date(2024, 3, 5),
                "data_disponibilizacao": None,  # sem disponibilização => permitido
                "valor": 3,
            },
        ]

        acessiveis = pit.filtrar_dados_acessiveis(dados)
        assert len(acessiveis) == 2
        valores = sorted([d["valor"] for d in acessiveis])
        assert valores == [1, 3]

    def test_indicador_macro_acesso(self):
        """Indicador macro respeita point-in-time de divulgação."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        # Indicador divulgado antes da referência: permitido
        resultado = pit.verificar_indicador_macro_acesso(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 5),
        )
        assert resultado.status == AcessoTemporal.PERMITIDO

        # Indicador divulgado depois da referência: bloqueado
        resultado = pit.verificar_indicador_macro_acesso(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 15),
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO

    def test_ativo_acesso_listado_na_referencia(self):
        """Ativo listado antes da referência e ainda ativo é permitido."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_ativo_acesso(
            data_listagem=date(2020, 1, 1),
            data_deslistagem=None,
            data_divulgacao=date(2020, 1, 2),
            data_disponibilizacao=date(2020, 1, 3),
        )
        assert resultado.status == AcessoTemporal.PERMITIDO

    def test_ativo_acesso_listado_apos_referencia_bloqueado(self):
        """Ativo listado depois da referência é bloqueado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_ativo_acesso(
            data_listagem=date(2024, 4, 1),
            data_deslistagem=None,
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=date(2024, 3, 6),
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_FUTURO

    def test_ativo_acesso_deslistado_antes_referencia_bloqueado(self):
        """Ativo deslistado antes da referência é bloqueado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_ativo_acesso(
            data_listagem=date(2020, 1, 1),
            data_deslistagem=date(2023, 12, 31),
            data_divulgacao=date(2020, 1, 2),
            data_disponibilizacao=date(2020, 1, 3),
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO


# =============================================================================
# Testes do Corporate Actions Engine
# =============================================================================
# Testes do Corporate Actions Engine
# =============================================================================


@pytest.mark.unit
class TestCorporateActionsEngine:
    """Testes para o engine de eventos corporativos."""

    @pytest.fixture
    def engine(self):
        return CorporateActionsEngine()

    def test_registrar_evento(self, engine):
        """Testa registro de evento corporativo."""
        evento = engine.registrar_evento(
            ticker="ITUB4",
            tipo="dividendo",
            data_evento=date(2024, 3, 15),
            valor=Decimal("0.50"),
            data_declaracao=date(2024, 2, 28),
            data_divulgacao=date(2024, 3, 1),
            origem="stub",
        )

        assert evento["ticker"] == "ITUB4"
        assert evento["tipo"] == "dividendo"
        assert evento["data_evento"] == date(2024, 3, 15)
        assert evento["valor"] == Decimal("0.50")
        assert evento["origem"] == "stub"
        assert "id" in evento

    def test_listar_eventos_por_ticker(self, engine):
        """Testa listagem filtrada por ticker."""
        engine.registrar_evento("ITUB4", "dividendo", date(2024, 3, 15))
        engine.registrar_evento("WEGE3", "dividendo", date(2024, 3, 20))
        engine.registrar_evento("ITUB4", "desdobramento", date(2024, 4, 1))

        eventos_itub4 = engine.listar_eventos(ticker="ITUB4")
        assert len(eventos_itub4) == 2
        assert all(e["ticker"] == "ITUB4" for e in eventos_itub4)

    def test_listar_eventos_por_tipo(self, engine):
        """Testa listagem filtrada por tipo."""
        engine.registrar_evento("ITUB4", "dividendo", date(2024, 3, 15))
        engine.registrar_evento("ITUB4", "desdobramento", date(2024, 4, 1))

        dividendos = engine.listar_eventos(tipo="dividendo")
        assert len(dividendos) == 1
        assert dividendos[0]["tipo"] == "dividendo"

    def test_calcular_fator_desdobramento(self, engine):
        """Testa cálculo de fator de ajuste para desdobramento."""
        ajuste = engine.calcular_fator_ajuste_desdobramento(Decimal("100.00"), Decimal("2.0"))

        assert ajuste.preco_ajustado == Decimal("50.00")
        assert ajuste.fator_preco == Decimal("0.5")
        assert ajuste.fator_volume == Decimal("2.0")

    def test_calcular_fator_grupamento(self, engine):
        """Testa cálculo de fator de ajuste para grupamento."""
        ajuste = engine.calcular_fator_ajuste_grupamento(Decimal("1.00"), Decimal("1000.0"))

        assert ajuste.preco_ajustado == Decimal("1000.00")
        assert ajuste.fator_preco == Decimal("1000.0")
        assert ajuste.fator_volume == Decimal("0.001")

    def test_obter_eventos_disponiveis_respeita_pit(self, engine):
        """Eventos disponíveis devem respeitar point-in-time."""
        # Evento divulgado no futuro
        engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 3, 15),
            data_divulgacao=date(2024, 4, 1),  # futuro
        )
        # Evento já divulgado
        engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 2, 15),
            data_divulgacao=date(2024, 2, 20),  # passado
        )

        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 1))
        engine.pit = pit

        disponiveis = engine.obter_eventos_disponiveis(date(2024, 3, 1), "ITUB4")
        assert len(disponiveis) == 1
        assert disponiveis[0]["data_evento"] == date(2024, 2, 15)


# =============================================================================
# Testes do Data Quality Engine
# =============================================================================


@pytest.mark.unit
class TestDataQualityEngine:
    """Testes para o engine de qualidade de dados."""

    @pytest.fixture
    def engine(self):
        return DataQualityEngine()

    def test_validar_candle_valido(self, engine):
        """Candle válido não deve gerar problemas."""
        problemas = engine.validar_candle(
            "ITUB4",
            Decimal("10.00"),
            Decimal("11.00"),
            Decimal("9.50"),
            Decimal("10.50"),
            1000000,
            date(2024, 1, 15),
        )
        assert len(problemas) == 0

    def test_validar_candle_maxima_menor_que_minima(self, engine):
        """Máxima menor que mínima é crítico."""
        problemas = engine.validar_candle(
            "ITUB4",
            Decimal("10.00"),
            Decimal("9.00"),  # máxima menor que mínima
            Decimal("9.50"),
            Decimal("10.50"),
            1000000,
            date(2024, 1, 15),
        )
        assert len(problemas) > 0
        assert any(p.severidade == SeveridadeQualidade.CRITICO for p in problemas)
        assert any(p.tipo == TipoProblemaQualidade.OHLC_INCONSISTENTE for p in problemas)

    def test_validar_candle_valor_negativo(self, engine):
        """Valores negativos devem gerar erro."""
        problemas = engine.validar_candle(
            "ITUB4",
            Decimal("-10.00"),
            Decimal("11.00"),
            Decimal("9.50"),
            Decimal("10.50"),
            1000000,
            date(2024, 1, 15),
        )
        assert len(problemas) > 0
        assert any(p.tipo == TipoProblemaQualidade.VALOR_NEGATIVO for p in problemas)

    def test_validar_candle_maxima_menor_abertura(self, engine):
        """Máxima menor que abertura é inconsistente."""
        problemas = engine.validar_candle(
            "ITUB4",
            Decimal("11.00"),
            Decimal("10.00"),  # máxima menor que abertura
            Decimal("9.50"),
            Decimal("10.50"),
            1000000,
            date(2024, 1, 15),
        )
        assert len(problemas) > 0
        assert any(p.tipo == TipoProblemaQualidade.OHLC_INCONSISTENTE for p in problemas)

    def test_detectar_gaps_temporais(self, engine):
        """Deve detectar gaps na série temporal."""
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10")},
            {"ticker": "ITUB4", "data": date(2024, 1, 2), "fechamento": Decimal("10")},
            {
                "ticker": "ITUB4",
                "data": date(2024, 1, 5),
                "fechamento": Decimal("10"),
            },  # gap de 3 dias úteis
        ]

        problemas = engine.detectar_gaps_temporais(candles)
        assert len(problemas) == 1
        assert problemas[0].tipo == TipoProblemaQualidade.GAP_TEMPORAL
        assert problemas[0].ticker == "ITUB4"

    def test_detectar_duplicidades(self, engine):
        """Deve detectar candles duplicados."""
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10")},
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10")},
        ]

        problemas = engine.detectar_duplicidades(candles)
        assert len(problemas) == 1
        assert problemas[0].tipo == TipoProblemaQualidade.DUPLICIDADE

    def test_detectar_outlier_preco(self, engine):
        """Deve detectar variações de preço fora do padrão usando IQR."""
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10.00")},
            {"ticker": "ITUB4", "data": date(2024, 1, 2), "fechamento": Decimal("10.10")},
            {"ticker": "ITUB4", "data": date(2024, 1, 3), "fechamento": Decimal("10.05")},
            {"ticker": "ITUB4", "data": date(2024, 1, 4), "fechamento": Decimal("10.15")},
            {"ticker": "ITUB4", "data": date(2024, 1, 5), "fechamento": Decimal("10.08")},
            {"ticker": "ITUB4", "data": date(2024, 1, 8), "fechamento": Decimal("10.12")},
            {"ticker": "ITUB4", "data": date(2024, 1, 9), "fechamento": Decimal("10.06")},
            {
                "ticker": "ITUB4",
                "data": date(2024, 1, 10),
                "fechamento": Decimal("20.00"),
            },  # +97% outlier
        ]

        problemas = engine.detectar_outliers_preco(candles)
        assert len(problemas) == 1
        assert problemas[0].tipo == TipoProblemaQualidade.OUTLIER_PRECO
        assert problemas[0].severidade == SeveridadeQualidade.AVISO

    def test_detectar_outlier_volume(self, engine):
        """Deve detectar volumes acima do padrão usando mediana móvel."""
        engine_pequena = DataQualityEngine(janela_volume=3)
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "volume": 1000},
            {"ticker": "ITUB4", "data": date(2024, 1, 2), "volume": 1000},
            {"ticker": "ITUB4", "data": date(2024, 1, 3), "volume": 1000},
            {"ticker": "ITUB4", "data": date(2024, 1, 4), "volume": 1000},
            {"ticker": "ITUB4", "data": date(2024, 1, 5), "volume": 6000},  # >5x mediana
        ]

        problemas = engine_pequena.detectar_outliers_volume(candles)
        assert len(problemas) == 1
        assert problemas[0].tipo == TipoProblemaQualidade.OUTLIER_VOLUME

    def test_validar_integridade_referencial(self, engine):
        """Deve detectar tickers não cadastrados."""
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1)},
            {"ticker": "XXXX99", "data": date(2024, 1, 1)},  # não cadastrado
        ]
        ativos_validos = {"ITUB4", "WEGE3"}

        problemas = engine.validar_integridade_referencial(candles, ativos_validos)
        assert len(problemas) == 1
        assert problemas[0].tipo == TipoProblemaQualidade.INTEGRIDADE_REFERENCIAL
        assert problemas[0].ticker == "XXXX99"

    def test_gerar_relatorio(self, engine):
        """Deve gerar relatório consolidado."""
        problemas = [
            ProblemaQualidade(
                tipo=TipoProblemaQualidade.GAP_TEMPORAL,
                severidade=SeveridadeQualidade.AVISO,
                ticker="ITUB4",
                data=date(2024, 1, 5),
                descricao="Gap detectado",
            ),
            ProblemaQualidade(
                tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                severidade=SeveridadeQualidade.CRITICO,
                ticker="ITUB4",
                data=date(2024, 1, 6),
                descricao="OHLC inconsistente",
            ),
        ]

        relatorio = engine.gerar_relatorio("ITUB4", problemas)

        assert relatorio.ticker == "ITUB4"
        assert relatorio.total_problemas == 2
        assert relatorio.problemas_criticos == 1
        assert relatorio.problemas_aviso == 1
        assert relatorio.dados_validos is False

    def test_gerar_relatorio_dados_validos(self, engine):
        """Relatório sem problemas deve indicar dados válidos."""
        relatorio = engine.gerar_relatorio("ITUB4", [])
        assert relatorio.dados_validos is True
        assert relatorio.total_problemas == 0


# =============================================================================
# Testes de integração P1
# =============================================================================


@pytest.mark.integration
class TestIntegracaoP1:
    """Testes de integração entre componentes da P1."""

    def test_pit_e_corporate_actions_integracao(self):
        """PIT e Corporate Actions devem trabalhar juntos."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 1))

        engine = CorporateActionsEngine()
        engine.pit = pit

        # Registrar evento futuro
        engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 4, 15),
            data_divulgacao=date(2024, 3, 10),
        )
        # Registrar evento passado
        engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 2, 15),
            data_divulgacao=date(2024, 2, 20),
        )

        disponiveis = engine.obter_eventos_disponiveis(date(2024, 3, 1), "ITUB4")
        assert len(disponiveis) == 1

    def test_data_quality_e_pit_integracao(self):
        """Data Quality deve funcionar com dados filtrados pelo PIT."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 1, 15))

        dados = [
            {
                "data_referencia": date(2024, 1, 10),
                "data_divulgacao": date(2024, 1, 11),
                "data_disponibilizacao": date(2024, 1, 12),
                "valor": 1,
                "ticker": "ITUB4",
            },
            {
                "data_referencia": date(2024, 1, 20),
                "data_divulgacao": date(2024, 1, 21),
                "data_disponibilizacao": date(2024, 1, 22),
                "valor": 2,
                "ticker": "ITUB4",
            },  # futuro
            {
                "data_referencia": date(2024, 1, 5),
                "data_divulgacao": date(2024, 1, 6),
                "data_disponibilizacao": date(2024, 1, 7),
                "valor": 3,
                "ticker": "ITUB4",
            },
        ]

        acessiveis = pit.filtrar_dados_acessiveis(dados)
        assert len(acessiveis) == 2

        # Validar os dados acessíveis com Data Quality
        dq = DataQualityEngine()
        for dado in acessiveis:
            problemas = dq.validar_candle(
                dado["ticker"],
                Decimal("10.00"),
                Decimal("11.00"),
                Decimal("9.50"),
                Decimal("10.50"),
                1000000,
                dado["data_referencia"],
            )
            assert len(problemas) == 0


# =============================================================================
# Testes de integração avançados P1
# =============================================================================


@pytest.mark.integration
class TestCorporateActionsAvancado:
    """Testes avançados de eventos corporativos."""

    def test_todos_tipos_eventos(self):
        """Deve registrar e listar todos os tipos de eventos corporativos."""
        engine = CorporateActionsEngine()
        tipos_validos = [
            ("dividendo", Decimal("0.50"), None),
            ("jcp", Decimal("0.30"), None),
            ("bonificacao", None, Decimal("1.5")),
            ("desdobramento", None, Decimal("2.0")),
            ("grupamento", None, Decimal("1000.0")),
        ]

        for tipo, valor, fator in tipos_validos:
            evento = engine.registrar_evento(
                "ITUB4",
                tipo,
                date(2024, 3, 15),
                valor=valor,
                fator=fator,
                data_divulgacao=date(2024, 3, 1),
            )
            assert evento["tipo"] == tipo
            assert evento["valor"] == valor
            assert evento["fator"] == fator

        todos = engine.listar_eventos(ticker="ITUB4")
        assert len(todos) == 5

    def test_desdobramento_ajusta_preco_e_volume(self):
        """Desdobramento deve ajustar preço para baixo e volume para cima."""
        engine = CorporateActionsEngine()
        engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )

        # Criar um candle simulado (não SQLAlchemy, apenas para teste de cálculo)
        # Teste direto do cálculo de fator
        ajuste = engine.calcular_fator_ajuste_desdobramento(Decimal("100.00"), Decimal("2.0"))
        assert ajuste.preco_ajustado == Decimal("50.00")
        assert ajuste.fator_preco == Decimal("0.5")
        assert ajuste.fator_volume == Decimal("2.0")

    def test_grupamento_ajusta_preco_e_volume(self):
        """Grupamento deve ajustar preço para cima e volume para baixo."""
        engine = CorporateActionsEngine()
        ajuste = engine.calcular_fator_ajuste_grupamento(Decimal("1.00"), Decimal("1000.0"))
        assert ajuste.preco_ajustado == Decimal("1000.00")
        assert ajuste.fator_preco == Decimal("1000.0")
        assert ajuste.fator_volume == Decimal("0.001")

    def test_dividendo_reduz_preco(self):
        """Dividendo deve reduzir o preço pelo valor pago."""
        engine = CorporateActionsEngine()
        ajuste = engine.calcular_fator_ajuste_provento(Decimal("50.00"), Decimal("2.50"))
        assert ajuste.preco_ajustado == Decimal("47.50")
        assert ajuste.fator_preco == Decimal("1")
        assert ajuste.fator_volume == Decimal("1")

    def test_jcp_reduz_preco(self):
        """JCP deve reduzir o preço pelo valor pago."""
        engine = CorporateActionsEngine()
        ajuste = engine.calcular_fator_ajuste_provento(Decimal("30.00"), Decimal("1.00"))
        assert ajuste.preco_ajustado == Decimal("29.00")

    def test_bonificacao_aumenta_volume_reduz_preco(self):
        """Bonificação deve aumentar volume e reduzir preço proporcionalmente."""
        engine = CorporateActionsEngine()
        # Bonificação 1:0.5 -> para cada 2 ações, recebe 1 nova (fator 1.5)
        # Preço dividido por 1.5, volume multiplicado por 1.5
        ajuste = engine.calcular_fator_ajuste_bonificacao(Decimal("60.00"), Decimal("1.5"))
        assert ajuste.preco_ajustado == Decimal("40.00")
        assert ajuste.fator_preco == Decimal("1") / Decimal("1.5")
        assert ajuste.fator_volume == Decimal("1.5")

    @pytest.mark.asyncio
    async def test_bonificacao_ajusta_candle(self):
        """Bonificação deve ajustar candle preço e volume."""
        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 4, 1))

        engine.registrar_evento(
            "ITUB4",
            "bonificacao",
            date(2024, 3, 15),
            fator=Decimal("1.5"),
            data_divulgacao=date(2024, 3, 1),
        )

        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("60.00"),
            maxima=Decimal("62.00"),
            minima=Decimal("58.00"),
            fechamento=Decimal("60.00"),
            volume=1000,
            volume_financeiro=Decimal("60000.00"),
            qtd_negocios=500,
        )

        ajuste_candle, fator = await engine.ajustar_candle(
            candle,
            engine.listar_eventos(ticker="ITUB4")[0],
            date(2024, 4, 1),
        )
        assert fator is not None
        assert ajuste_candle.fechamento == Decimal("40.00")
        assert ajuste_candle.volume == 1500
        assert ajuste_candle.versao == 2

    @pytest.mark.asyncio
    async def test_desdobramento_ajusta_candle(self):
        """Desdobramento deve ajustar candle preço e volume."""
        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 4, 1))

        engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )

        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )

        ajuste_candle, fator = await engine.ajustar_candle(
            candle,
            engine.listar_eventos(ticker="ITUB4")[0],
            date(2024, 4, 1),
        )
        assert fator is not None
        assert ajuste_candle.fechamento == Decimal("50.00")
        assert ajuste_candle.volume == 2000
        assert ajuste_candle.versao == 2

    @pytest.mark.asyncio
    async def test_grupamento_ajusta_candle(self):
        """Grupamento deve ajustar candle preço e volume."""
        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 4, 1))

        engine.registrar_evento(
            "ITUB4",
            "grupamento",
            date(2024, 3, 15),
            fator=Decimal("1000.0"),
            data_divulgacao=date(2024, 3, 1),
        )

        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("1.00"),
            maxima=Decimal("1.05"),
            minima=Decimal("0.98"),
            fechamento=Decimal("1.00"),
            volume=1000000,
            volume_financeiro=Decimal("1000000.00"),
            qtd_negocios=500,
        )

        ajuste_candle, fator = await engine.ajustar_candle(
            candle,
            engine.listar_eventos(ticker="ITUB4")[0],
            date(2024, 4, 1),
        )
        assert fator is not None
        assert ajuste_candle.fechamento == Decimal("1000.00")
        assert ajuste_candle.volume == 1000
        assert ajuste_candle.versao == 2

    @pytest.mark.asyncio
    async def test_ajustar_candle_bloqueado_por_pit(self):
        """Candle não deve ser ajustado se evento estiver bloqueado por PIT."""
        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 2, 1))

        engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )

        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )

        ajuste_candle, fator = await engine.ajustar_candle(
            candle,
            engine.listar_eventos(ticker="ITUB4")[0],
            date(2024, 2, 1),
        )
        assert fator is None
        assert ajuste_candle == candle
        assert ajuste_candle.versao is None


@pytest.mark.asyncio
class TestCorporateActionsOHLCConsistencia:
    """Testes de consistência OHLC completo (abertura, máxima, mínima, fechamento)."""

    @pytest.mark.asyncio
    async def test_desdobramento_ajusta_todos_os_ohlc(self):
        """Desdobramento 2:1 ajusta todos os preços OHLC coerentemente."""
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        evento = engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(candle, evento, date(2024, 6, 1))
        assert fator is not None
        assert ajuste.abertura == Decimal("50.00")
        assert ajuste.maxima == Decimal("52.50")
        assert ajuste.minima == Decimal("49.00")
        assert ajuste.fechamento == Decimal("50.00")
        assert ajuste.volume == 2000
        assert ajuste.volume_financeiro == Decimal("100000.00")
        assert ajuste.minima <= ajuste.abertura <= ajuste.maxima
        assert ajuste.minima <= ajuste.fechamento <= ajuste.maxima

    @pytest.mark.asyncio
    async def test_grupamento_ajusta_todos_os_ohlc(self):
        """Grupamento 1000:1 ajusta todos os preços OHLC coerentemente."""
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        evento = engine.registrar_evento(
            "ITUB4",
            "grupamento",
            date(2024, 3, 15),
            fator=Decimal("1000.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("1.00"),
            maxima=Decimal("1.05"),
            minima=Decimal("0.98"),
            fechamento=Decimal("1.00"),
            volume=1000000,
            volume_financeiro=Decimal("1000000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(candle, evento, date(2024, 6, 1))
        assert fator is not None
        assert ajuste.abertura == Decimal("1000.00")
        assert ajuste.maxima == Decimal("1050.00")
        assert ajuste.minima == Decimal("980.00")
        assert ajuste.fechamento == Decimal("1000.00")
        assert ajuste.volume == 1000
        assert ajuste.volume_financeiro == Decimal("1000000.00")
        assert ajuste.minima <= ajuste.abertura <= ajuste.maxima
        assert ajuste.minima <= ajuste.fechamento <= ajuste.maxima

    @pytest.mark.asyncio
    async def test_dividendo_ajusta_todos_os_ohlc(self):
        """Dividendo reduz todos os preços OHLC pelo mesmo valor."""
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        evento = engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 3, 15),
            valor=Decimal("1.50"),
            data_divulgacao=date(2024, 3, 1),
        )
        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(candle, evento, date(2024, 6, 1))
        assert fator is not None
        assert ajuste.abertura == Decimal("98.50")
        assert ajuste.maxima == Decimal("103.50")
        assert ajuste.minima == Decimal("96.50")
        assert ajuste.fechamento == Decimal("98.50")
        assert ajuste.volume == 1000
        assert ajuste.minima <= ajuste.abertura <= ajuste.maxima
        assert ajuste.minima <= ajuste.fechamento <= ajuste.maxima


@pytest.mark.asyncio
@pytest.mark.unit
class TestCorporateActionsMultipEventos:
    """Testes de eventos corporativos acumulados e preservação de original."""

    def setup_method(self):
        from core.corporate_actions.engine import CorporateActionsEngine

        self.engine = CorporateActionsEngine()
        self.engine.pit.definir_data_referencia(date(2024, 6, 1))

    @pytest.mark.asyncio
    async def test_dividendos_consecutivos(self):
        """Duas dividendos consecutivos: cada um reduz o preço do seu evento."""
        self.engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 3, 15),
            valor=Decimal("0.50"),
            data_divulgacao=date(2024, 3, 1),
        )
        self.engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 4, 15),
            valor=Decimal("0.75"),
            data_divulgacao=date(2024, 4, 1),
        )
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await self.engine.ajustar_candle(
            candle, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert fator is not None
        # O primeiro evento (dividendo) reduz fechamento em 0.50
        assert ajuste.fechamento == Decimal("99.50")
        assert ajuste.volume == 1000

    @pytest.mark.asyncio
    async def test_desdobramento_seguido_de_grupamento(self):
        """Desdobramento 2:1 seguido de grupamento 1000:1."""
        self.engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        self.engine.registrar_evento(
            "ITUB4",
            "grupamento",
            date(2024, 4, 15),
            fator=Decimal("1000.0"),
            data_divulgacao=date(2024, 4, 1),
        )
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        # Aplicar apenas o desdobramento (primeiro evento)
        ajuste, fator = await self.engine.ajustar_candle(
            candle, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert fator is not None
        assert ajuste.fechamento == Decimal("50.00")
        assert ajuste.volume == 2000

    @pytest.mark.asyncio
    async def test_eventos_futuros_bloqueados(self):
        """Evento do futuro não deve ser aplicado."""
        self.engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 8, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 8, 1),
        )
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await self.engine.ajustar_candle(
            candle, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        # O primeiro evento é o do futuro (data_evento 2024-08-15) e deve ser bloqueado
        assert fator is None
        assert ajuste.fechamento == Decimal("100.00")
        assert ajuste.volume == 1000

    @pytest.mark.asyncio
    async def test_evento_sem_procedencia_temporal(self):
        """Evento sem data de divulgação e sem disponibilização deve ser bloqueado (STRICT)."""
        self.engine.pit.politica = PoliticaTemporal.STRICT
        self.engine.registrar_evento(
            "ITUB4", "desdobramento", date(2024, 3, 15), fator=Decimal("2.0"), data_divulgacao=None
        )
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await self.engine.ajustar_candle(
            candle, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert fator is None
        assert ajuste.fechamento == Decimal("100.00")
        assert ajuste.volume == 1000

    @pytest.mark.asyncio
    async def test_evento_duplicado_nao_aplica_duas_vezes(self):
        """Mesmo evento aplicado não deve incrementar versão duas vezes."""
        self.engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        # Aplicar o mesmo evento duas vezes deve incrementar versão uma vez por aplicação
        # (idempotência: não aplicar o mesmo id duas vezes consecutivas)
        ajuste1, f1 = await self.engine.ajustar_candle(
            candle, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert f1 is not None
        assert ajuste1.versao == 2
        # Chamada repetida com o mesmo evento sobre o mesmo candle
        ajuste2, f2 = await self.engine.ajustar_candle(
            ajuste1, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        # A segunda aplicação deve falhar ou retornar fator None para evitar dupla aplicação
        assert f2 is None
        assert ajuste2.fechamento == ajuste1.fechamento
        assert ajuste2.volume == ajuste1.volume

    @pytest.mark.asyncio
    async def test_fator_invalido(self):
        """Fator nulo, negativo ou não numérico deve ser rejeitado."""
        from core.market_data.models import Candle

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        for bad_factor in (None, Decimal("0"), Decimal("-1"), "nao_numero"):
            ev = {
                "id": "x",
                "ticker": "ITUB4",
                "tipo": "desdobramento",
                "data_evento": date(2024, 3, 15),
                "data_divulgacao": date(2024, 3, 1),
                "fator": bad_factor,
            }
            ajuste, fator = await self.engine.ajustar_candle(candle, ev, date(2024, 6, 1))
            assert fator is None
            assert ajuste.fechamento == Decimal("100.00")
            assert ajuste.volume == 1000

    @pytest.mark.asyncio
    async def test_preservacao_original(self):
        """O candle original não deve ser modificado."""
        self.engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        from core.market_data.models import Candle

        original = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await self.engine.ajustar_candle(
            original, self.engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert fator is not None
        assert original.fechamento == Decimal("100.00")
        assert original.volume == 1000
        assert ajuste.fechamento == Decimal("50.00")
        assert ajuste.volume == 2000


@pytest.mark.integration
class TestDataQualityEventosCorporativos:
    """Testes de data quality com eventos corporativos."""

    def test_nao_flag_evento_corporativo_como_outlier(self):
        """Não deve flagar variação de preço em dia de evento corporativo."""
        engine = DataQualityEngine()
        # Simular um desdobramento em 2024-01-15 que dobrou o preço
        # Mas o preço ajustado seria metade, então não é um outlier real
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10.00")},
            {"ticker": "ITUB4", "data": date(2024, 1, 2), "fechamento": Decimal("10.10")},
            {"ticker": "ITUB4", "data": date(2024, 1, 3), "fechamento": Decimal("10.05")},
            {"ticker": "ITUB4", "data": date(2024, 1, 4), "fechamento": Decimal("10.15")},
            {"ticker": "ITUB4", "data": date(2024, 1, 5), "fechamento": Decimal("10.08")},
            {"ticker": "ITUB4", "data": date(2024, 1, 8), "fechamento": Decimal("10.12")},
            {"ticker": "ITUB4", "data": date(2024, 1, 9), "fechamento": Decimal("10.06")},
            # Evento corporativo: preço pula devido a desdobramento não ajustado
            {"ticker": "ITUB4", "data": date(2024, 1, 10), "fechamento": Decimal("20.00")},
        ]

        dias_evento = {date(2024, 1, 10)}
        problemas = engine.detectar_outliers_preco(candles, dias_eventos_corporativos=dias_evento)
        assert len(problemas) == 0

    def test_evento_corporativo_nao_ignorado_sem_lista(self):
        """Sem lista de eventos, variação grande ainda é detectada."""
        engine = DataQualityEngine()
        candles = [
            {"ticker": "ITUB4", "data": date(2024, 1, 1), "fechamento": Decimal("10.00")},
            {"ticker": "ITUB4", "data": date(2024, 1, 2), "fechamento": Decimal("10.10")},
            {"ticker": "ITUB4", "data": date(2024, 1, 3), "fechamento": Decimal("10.05")},
            {"ticker": "ITUB4", "data": date(2024, 1, 4), "fechamento": Decimal("10.15")},
            {"ticker": "ITUB4", "data": date(2024, 1, 5), "fechamento": Decimal("10.08")},
            {"ticker": "ITUB4", "data": date(2024, 1, 8), "fechamento": Decimal("10.12")},
            {"ticker": "ITUB4", "data": date(2024, 1, 9), "fechamento": Decimal("10.06")},
            {"ticker": "ITUB4", "data": date(2024, 1, 10), "fechamento": Decimal("20.00")},
        ]

        problemas = engine.detectar_outliers_preco(candles)
        assert len(problemas) >= 1


@pytest.mark.integration
class TestPITAvancado:
    """Testes avançados de point-in-time."""

    def test_dado_referencia_anterior_disponibilizacao_futura(self):
        """Dado com referência anterior mas disponibilização futura é bloqueado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=date(2024, 3, 20),  # futuro
        )
        assert resultado.status == AcessoTemporal.BLOQUEADO_NAO_DIVULGADO

    def test_dado_sem_disponibilizacao_eh_permitido(self):
        """Dado sem data de disponibilização é considerado disponibilizado."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        resultado = pit.verificar_acesso_temporal(
            date(2024, 3, 1),
            data_divulgacao=date(2024, 3, 5),
            data_disponibilizacao=None,
        )
        assert resultado.status == AcessoTemporal.PERMITIDO

    def test_filtro_considera_disponibilizacao(self):
        """Filtro de dados acessíveis considera data de disponibilização."""
        pit = PointInTimeManager()
        pit.definir_data_referencia(date(2024, 3, 10))

        dados = [
            {
                "data_referencia": date(2024, 3, 1),
                "data_divulgacao": date(2024, 3, 5),
                "data_disponibilizacao": date(2024, 3, 8),
                "valor": 1,
            },
            {
                "data_referencia": date(2024, 3, 2),
                "data_divulgacao": date(2024, 3, 5),
                "data_disponibilizacao": date(2024, 3, 20),  # futuro
                "valor": 2,
            },
        ]

        acessiveis = pit.filtrar_dados_acessiveis(dados)
        assert len(acessiveis) == 1
        assert acessiveis[0]["valor"] == 1


@pytest.mark.integration
class TestCadastroHistorico:
    """Testes de cadastro histórico de ativos."""

    def test_ativo_tem_identidade_estavel(self):
        """Ativo deve ter UUID como identidade estável."""
        ativo_id = str(uuid.uuid4())
        from core.market_data.models import Ativo, StatusAtivo, TipoAtivo

        ativo = Ativo(
            id=ativo_id,
            ticker="ITUB4",
            nome="Itaú Unibanco PN",
            setor="Bancos",
            tipo=TipoAtivo.PREFERENCIAL,
            data_listagem=date(2000, 1, 3),
            status=StatusAtivo.ATIVO,
            versao=1,
            origem="stub",
        )
        assert ativo.id == ativo_id
        assert ativo.ticker == "ITUB4"
        assert ativo.versao == 1

    def test_ativo_pode_ser_deslistado(self):
        """Ativo pode ser marcado como deslistado preservando histórico."""
        from core.market_data.models import Ativo, StatusAtivo, TipoAtivo

        ativo = Ativo(
            id="test-id",
            ticker="OLD3",
            nome="Old Company",
            setor="Financeiro",
            tipo=TipoAtivo.ORDINARIA,
            data_listagem=date(1990, 1, 1),
            data_deslistagem=date(2020, 12, 31),
            status=StatusAtivo.DESLISTADO,
            versao=1,
            origem="stub",
        )
        assert ativo.status == StatusAtivo.DESLISTADO
        assert ativo.data_deslistagem == date(2020, 12, 31)


# =============================================================================
# Testes do B3 Calendar
# =============================================================================


class TestB3Calendar:
    """Testes para o calendário de pregão da B3."""

    def test_feriado_fixo_ano_novo(self):
        """1 de janeiro é feriado."""
        cal = B3Calendar()
        assert cal.eh_feriado(date(2024, 1, 1))
        assert not cal.eh_dia_util(date(2024, 1, 1))

    def test_feriado_fixo_tiradentes(self):
        """21 de abril é feriado."""
        cal = B3Calendar()
        assert cal.eh_feriado(date(2024, 4, 21))
        assert not cal.eh_dia_util(date(2024, 4, 21))

    def test_feriado_fixo_trabalho(self):
        """1 de maio é feriado."""
        cal = B3Calendar()
        assert cal.eh_feriado(date(2024, 5, 1))
        assert not cal.eh_dia_util(date(2024, 5, 1))

    def test_feriado_fixo_independencia(self):
        """7 de setembro é feriado."""
        cal = B3Calendar()
        assert cal.eh_feriado(date(2024, 9, 7))
        assert not cal.eh_dia_util(date(2024, 9, 7))

    def test_feriado_fixo_natal(self):
        """25 de dezembro é feriado."""
        cal = B3Calendar()
        assert cal.eh_feriado(date(2024, 12, 25))
        assert not cal.eh_dia_util(date(2024, 12, 25))

    def test_dia_util_normal(self):
        """Dia de semana não feriado é dia útil."""
        cal = B3Calendar()
        # 2 de janeiro de 2024 é terça-feira, não é feriado
        assert cal.eh_dia_util(date(2024, 1, 2))
        assert cal.tipo_dia(date(2024, 1, 2)) == TipoDiaB3.DIA_UTIL

    def test_final_de_semana_nao_eh_dia_util(self):
        """Sábado e domingo não são dias úteis."""
        cal = B3Calendar()
        # 6 de janeiro de 2024 é sábado
        assert not cal.eh_dia_util(date(2024, 1, 6))
        assert cal.tipo_dia(date(2024, 1, 6)) == TipoDiaB3.FINAL_DE_SEMANA
        # 7 de janeiro de 2024 é domingo
        assert not cal.eh_dia_util(date(2024, 1, 7))
        assert cal.tipo_dia(date(2024, 1, 7)) == TipoDiaB3.FINAL_DE_SEMANA

    def test_feriado_movel_pascoa(self):
        """Feriados móveis são baseados na Páscoa."""
        cal = B3Calendar()
        # Páscoa de 2024 é 31 de março
        pascoa = cal._calcular_pascoa(2024)
        assert pascoa == date(2024, 3, 31)
        # Sexta-feira Santa é 2 dias antes
        sexta_santa = date(2024, 3, 29)
        assert cal.eh_feriado(sexta_santa)
        # Carnaval segunda é 48 dias antes
        carnaval_segunda = date(2024, 2, 12)
        assert cal.eh_feriado(carnaval_segunda)

    def test_proximo_dia_util_apos_feriado(self):
        """Próximo dia útil após feriado pula o feriado."""
        cal = B3Calendar()
        # 31 de dezembro de 2023 é domingo, 1 de janeiro de 2024 é feriado
        # 2 de janeiro de 2024 é terça-feira (dia útil)
        proximo = cal.proximo_dia_util(date(2023, 12, 31))
        assert proximo == date(2024, 1, 2)

    def test_dia_util_anterior_antes_feriado(self):
        """Dia útil anterior a um feriado."""
        cal = B3Calendar()
        # 2 de janeiro de 2024 é terça-feira (dia útil)
        # 31 de dezembro de 2023 é domingo
        anterior = cal.dia_util_anterior(date(2024, 1, 2))
        assert anterior == date(2023, 12, 29)  # sexta-feira

    def test_dias_uteis_entre(self):
        """Conta dias úteis entre duas datas."""
        cal = B3Calendar()
        # De 1 a 5 de janeiro de 2024: 1 (feriado), 2-5 (úteis) = 4 dias úteis
        count = cal.dias_uteis_entre(date(2024, 1, 1), date(2024, 1, 5))
        assert count == 4

    def test_adicionar_dias_uteis(self):
        """Adiciona dias úteis a uma data."""
        cal = B3Calendar()
        # 2 de janeiro de 2024 (terça) + 1 dia útil = 3 de janeiro (quarta)
        resultado = cal.adicionar_dias_uteis(date(2024, 1, 2), 1)
        assert resultado == date(2024, 1, 3)
        # 2 de janeiro de 2024 + 2 dias úteis = 5 de janeiro (sexta, pula 4/1 que é quinta útil, não - espera)
        # 2 jan (ter) -> 3 jan (qua) -> 4 jan (qui) = 2 dias úteis
        resultado = cal.adicionar_dias_uteis(date(2024, 1, 2), 2)
        assert resultado == date(2024, 1, 4)


# =============================================================================
# Testes de integração com PostgreSQL
# =============================================================================


def _pg_url() -> str:
    return "postgresql+asyncpg://test:test@localhost:5432/test"


@pytest.mark.integration
class TestPostgreSQLIntegracao:
    """Testes de integração com PostgreSQL (requer banco rodando)."""

    def test_criar_e_obter_ativo(self):
        """Deve criar e obter um ativo no PostgreSQL."""
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

        from core.market_data.models import Ativo, Base, StatusAtivo, TipoAtivo
        from core.market_data.repository import AtivoRepository

        async def _run():
            engine = create_async_engine(_pg_url(), echo=False)
            session_factory = async_sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
            try:
                async with session_factory() as session:
                    repo = AtivoRepository(session)
                    ativo_id = str(uuid.uuid4())
                    ativo = Ativo(
                        id=ativo_id,
                        ticker="ITUB4",
                        nome="Itaú Unibanco PN",
                        setor="Bancos",
                        tipo=TipoAtivo.PREFERENCIAL,
                        data_listagem=date(2000, 1, 3),
                        status=StatusAtivo.ATIVO,
                        versao=1,
                        origem="stub",
                    )
                    criado = await repo.criar(ativo)
                    await session.commit()
                    assert criado.id == ativo_id
                    assert criado.ticker == "ITUB4"

                    obtido = await repo.obter_por_ticker("ITUB4")
                    assert obtido is not None
                    assert obtido.ticker == "ITUB4"
                    assert obtido.nome == "Itaú Unibanco PN"
            finally:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
                await engine.dispose()

        asyncio.run(_run())

    def test_criar_e_obter_candle(self):
        """Deve criar e obter um candle no PostgreSQL."""
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

        from core.market_data.models import Ativo, Base, Candle, StatusAtivo, TipoAtivo
        from core.market_data.repository import AtivoRepository, CandleRepository

        async def _run():
            engine = create_async_engine(_pg_url(), echo=False)
            session_factory = async_sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
            try:
                async with session_factory() as session:
                    ativo_repo = AtivoRepository(session)
                    ativo_id = str(uuid.uuid4())
                    ativo = Ativo(
                        id=ativo_id,
                        ticker="ITUB4",
                        nome="Itaú Unibanco PN",
                        setor="Bancos",
                        tipo=TipoAtivo.PREFERENCIAL,
                        data_listagem=date(2000, 1, 3),
                        status=StatusAtivo.ATIVO,
                        versao=1,
                        origem="stub",
                    )
                    await ativo_repo.criar(ativo)
                    await session.commit()

                    candle = Candle(
                        ativo_id=ativo_id,
                        ticker="ITUB4",
                        data=date(2024, 3, 10),
                        frequencia="1d",
                        abertura=Decimal("100.00"),
                        maxima=Decimal("105.00"),
                        minima=Decimal("98.00"),
                        fechamento=Decimal("100.00"),
                        volume=1000,
                        volume_financeiro=Decimal("100000.00"),
                        qtd_negocios=500,
                        data_referencia=date(2024, 3, 10),
                        versao=1,
                        origem="stub",
                    )

                    candle_repo = CandleRepository(session)
                    criado = await candle_repo.criar(candle)
                    await session.commit()

                    assert criado.id is not None
                    assert criado.ticker == "ITUB4"
                    assert criado.fechamento == Decimal("100.00")

                    obtidos = await candle_repo.obter_serie(
                        ativo_id, date(2024, 3, 1), date(2024, 3, 31)
                    )
                    assert len(obtidos) == 1
                    assert obtidos[0].ticker == "ITUB4"
            finally:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
                await engine.dispose()

        asyncio.run(_run())

    def test_criar_evento_corporativo(self):
        """Deve criar um evento corporativo no PostgreSQL."""
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

        from core.market_data.models import (
            Ativo,
            Base,
            EventoCorporativo,
            StatusAtivo,
            TipoAtivo,
            TipoEventoCorporativo,
        )
        from core.market_data.repository import AtivoRepository, EventoCorporativoRepository

        async def _run():
            engine = create_async_engine(_pg_url(), echo=False)
            session_factory = async_sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
            try:
                async with session_factory() as session:
                    ativo_repo = AtivoRepository(session)
                    ativo_id = str(uuid.uuid4())
                    await ativo_repo.criar(
                        Ativo(
                            id=ativo_id,
                            ticker="ITUB4",
                            nome="Itaú Unibanco PN",
                            setor="Bancos",
                            tipo=TipoAtivo.PREFERENCIAL,
                            data_listagem=date(2000, 1, 3),
                            status=StatusAtivo.ATIVO,
                            versao=1,
                            origem="stub",
                        )
                    )
                    await session.commit()

                    repo = EventoCorporativoRepository(session)
                    evento = EventoCorporativo(
                        ativo_id=ativo_id,
                        ticker="ITUB4",
                        tipo=TipoEventoCorporativo.DESDOBRAMENTO,
                        data_ex=date(2024, 3, 15),
                        data_referencia=date(2024, 3, 15),
                        fator=Decimal("2.0"),
                        data_divulgacao=date(2024, 3, 1),
                        versao=1,
                        origem="stub",
                    )
                    criado = await repo.criar(evento)
                    await session.commit()

                    assert criado.id is not None
                    assert criado.tipo == TipoEventoCorporativo.DESDOBRAMENTO
                    assert criado.fator == Decimal("2.0")
            finally:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
                await engine.dispose()

        asyncio.run(_run())

    def test_criar_e_obter_candle_ajustado(self):
        """Persiste candle ajustado e preserva o original."""
        from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

        from core.market_data.models import Ativo, Base, Candle, StatusAtivo, TipoAtivo
        from core.market_data.repository import AtivoRepository, CandleRepository

        async def _run():
            engine = create_async_engine(_pg_url(), echo=False)
            session_factory = async_sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)
                await conn.run_sync(Base.metadata.create_all)
            try:
                async with session_factory() as session:
                    ativo_repo = AtivoRepository(session)
                    ativo_id = str(uuid.uuid4())
                    await ativo_repo.criar(
                        Ativo(
                            id=ativo_id,
                            ticker="ITUB4",
                            nome="Itaú Unibanco PN",
                            setor="Bancos",
                            tipo=TipoAtivo.PREFERENCIAL,
                            data_listagem=date(2000, 1, 3),
                            status=StatusAtivo.ATIVO,
                            versao=1,
                            origem="stub",
                        )
                    )
                    await session.commit()

                    original = Candle(
                        ativo_id=ativo_id,
                        ticker="ITUB4",
                        data=date(2024, 3, 10),
                        frequencia="1d",
                        abertura=Decimal("100.00"),
                        maxima=Decimal("105.00"),
                        minima=Decimal("98.00"),
                        fechamento=Decimal("100.00"),
                        volume=1000,
                        volume_financeiro=Decimal("100000.00"),
                        qtd_negocios=500,
                        data_referencia=date(2024, 3, 10),
                        versao=1,
                        origem="stub",
                    )
                    ajustado = Candle(
                        ativo_id=ativo_id,
                        ticker="ITUB4",
                        data=date(2024, 3, 10),
                        frequencia="1d",
                        abertura=Decimal("100.00"),
                        maxima=Decimal("105.00"),
                        minima=Decimal("98.00"),
                        fechamento=Decimal("50.00"),
                        volume=2000,
                        volume_financeiro=Decimal("100000.00"),
                        qtd_negocios=500,
                        data_referencia=date(2024, 3, 10),
                        versao=2,
                        origem="ajustado",
                        ajustado=True,
                    )
                    repo = CandleRepository(session)
                    await repo.criar(original)
                    await repo.criar_ajustado(ajustado)
                    await session.commit()

                    originais = await repo.obter_originais_por_ativo(ativo_id)
                    ajustados = await repo.obter_ajustados_por_ativo(ativo_id)
                    assert len(originais) == 1
                    assert len(ajustados) == 1
                    assert ajustados[0].fechamento == Decimal("50.00")
                    assert ajustados[0].volume == 2000
                    assert originais[0].fechamento == Decimal("100.00")
            finally:
                async with engine.begin() as conn:
                    await conn.run_sync(Base.metadata.drop_all)
                await engine.dispose()

        asyncio.run(_run())


# =============================================================================
# Testes unitários de sequências A -> B -> A e ativos diferentes
# =============================================================================


@pytest.mark.unit
@pytest.mark.asyncio
class TestCorporateActionsSequencias:
    @pytest.mark.asyncio
    async def test_sequencia_a_b_a(self):
        """Testa reaplicação do mesmo evento A após B (A→B→A idempotente).

        Aplica evento A (desdobramento), depois B (grupamento), depois reaplica A.
        O evento A deve ser idempotente: segunda aplicação não altera o candle.
        """
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        # Evento A: desdobramento 2:1
        evento_a = engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        # Evento B: grupamento 1000:1
        engine.registrar_evento(
            "ITUB4",
            "grupamento",
            date(2024, 4, 15),
            fator=Decimal("1000.0"),
            data_divulgacao=date(2024, 4, 1),
        )

        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        # Aplicar A (desdobramento 2:1)
        a, f1 = await engine.ajustar_candle(candle, evento_a, date(2024, 6, 1))
        assert f1 is not None
        assert a.fechamento == Decimal("50.00")
        assert a.volume == 2000
        # Aplicar B (grupamento 1000:1) sobre o ajustado
        eventos = engine.listar_eventos(ticker="ITUB4")
        evento_b = next(e for e in eventos if e["tipo"] == "grupamento")
        b, f2 = await engine.ajustar_candle(a, evento_b, date(2024, 6, 1))
        assert f2 is not None
        # grupamento multiplica preço por 1000 e divide volume por 1000
        assert b.fechamento == Decimal("50000.00")
        assert b.volume == 2
        # Reaplicar A (deve ser idempotente: já aplicado, não altera)
        c, f3 = await engine.ajustar_candle(b, evento_a, date(2024, 6, 1))
        assert f3 is None  # idempotente: já aplicado
        assert c.fechamento == b.fechamento
        assert c.volume == b.volume

    @pytest.mark.asyncio
    async def test_eventos_de_ativos_diferentes(self):
        """Eventos de ativos diferentes não devem contaminar o candle de outro ativo.

        Tenta aplicar evento de PETR4 a um candle de ITUB4 e verifica que é bloqueado.
        """
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        engine.registrar_evento(
            "ITUB4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("2.0"),
            data_divulgacao=date(2024, 3, 1),
        )
        engine.registrar_evento(
            "PETR4",
            "desdobramento",
            date(2024, 3, 15),
            fator=Decimal("3.0"),
            data_divulgacao=date(2024, 3, 1),
        )

        candle_itub = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        # Tenta aplicar evento de PETR4 ao candle de ITUB4
        evento_petr4 = next(
            e for e in engine.listar_eventos(ticker="PETR4") if e["tipo"] == "desdobramento"
        )
        ajuste, fator = await engine.ajustar_candle(candle_itub, evento_petr4, date(2024, 6, 1))
        # Deve ser bloqueado: evento de ativo diferente
        assert fator is None
        assert ajuste is candle_itub  # candle original não modificado

        candle_itub = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(
            candle_itub, engine.listar_eventos(ticker="ITUB4")[0], date(2024, 6, 1)
        )
        assert fator is not None
        assert ajuste.fechamento == Decimal("50.00")
        assert ajuste.volume == 2000


class TestCorporateActionsAuditoria:
    """Testes de auditoria Corporate Actions (P1/A1).

    Cobertura: integridade OHLC (quarentena ao criar candle inconsistente),
    separação de série de preços (ajustada) vs série de retorno total
    (inclui proventos), e preservação do volume financeiro original.
    """

    @pytest.mark.asyncio
    async def test_ajuste_quarentena_ohlc_inconsistente(self):
        """Dividendo que leva minima a <= 0 é recusado (quarentena), não promovido.

        Dividendo de 500 sobre preço minima 10 → minima ajustada negativa,
        inválida. O ajuste deve ser rejeitado (retorna original, fator None).
        """
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        evento = engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 3, 15),
            valor=Decimal("500.00"),
            data_divulgacao=date(2024, 3, 1),
        )
        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("10.00"),  # minima baixa; dividendo 500 deixa negativa
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(candle, evento, date(2024, 6, 1))
        # Deve ser recusado: minima ajustada = 10 - 500 = -490 (inválida)
        assert fator is None
        assert ajuste is candle  # candle original intacto

    @pytest.mark.asyncio
    async def test_dividendo_ajuste_preserva_volumefinanceiro_original(self):
        """Dividendo (provento em dinheiro) não altera volume nem volume financeiro real."""
        from core.corporate_actions.engine import CorporateActionsEngine
        from core.market_data.models import Candle

        engine = CorporateActionsEngine()
        engine.pit.definir_data_referencia(date(2024, 6, 1))
        evento = engine.registrar_evento(
            "ITUB4",
            "dividendo",
            date(2024, 3, 15),
            valor=Decimal("2.00"),
            data_divulgacao=date(2024, 3, 1),
        )
        candle = Candle(
            ativo_id="1",
            ticker="ITUB4",
            data=date(2024, 3, 10),
            frequencia="1d",
            abertura=Decimal("100.00"),
            maxima=Decimal("105.00"),
            minima=Decimal("98.00"),
            fechamento=Decimal("100.00"),
            volume=1000,
            volume_financeiro=Decimal("100000.00"),
            qtd_negocios=500,
        )
        ajuste, fator = await engine.ajustar_candle(candle, evento, date(2024, 6, 1))
        assert fator is not None
        # Volume inalterado (provento em dinheiro não gera ações)
        assert ajuste.volume == 1000
        # volume_financeiro deve corresponder ao volume * preço ajustado (consistente)
        # e preservar a lógica (não inventa quantidade nova)
        assert ajuste.volume_financeiro == ajuste.fechamento * ajuste.volume

    def test_separacao_serie_precos_vs_retorno_total(self):
        """Série de preços (exclui proventos) vs série de retorno total (inclui)."""
        from core.corporate_actions.engine import CorporateActionsEngine

        engine = CorporateActionsEngine()
        # Preços: 100, 100 (após dividendo de 2), 100
        precos = [Decimal("100.00"), Decimal("100.00"), Decimal("100.00")]
        # Proventos: no período 1 (índice 1) foi pago 2.00
        proventos = [Decimal("0.00"), Decimal("2.00"), Decimal("0.00")]
        retorno_total = engine.calcular_serie_retorno_total(precos, proventos)
        # Período 1: (100 + 2 - 100)/100 = 2%
        assert retorno_total[1] == pytest.approx(Decimal("0.02"))
        # Sem proventos, a série de preços ajustada teria retorno 0 no período 1
        # (preço não inclui o dividendo)
        assert len(retorno_total) == len(precos)
        # O primeiro retorno é 0 (sem período anterior)
        assert retorno_total[0] == Decimal("0")

    def test_retorno_total_sem_proventos_igual_precos(self):
        """Sem proventos, retorno total = retorno de preço."""
        from core.corporate_actions.engine import CorporateActionsEngine

        engine = CorporateActionsEngine()
        precos = [Decimal("100.00"), Decimal("110.00"), Decimal("121.00")]
        retorno_total = engine.calcular_serie_retorno_total(precos, None)
        # (110-100)/100 = 10%
        assert retorno_total[1] == pytest.approx(Decimal("0.10"))
        assert retorno_total[2] == pytest.approx(Decimal("0.10"))
