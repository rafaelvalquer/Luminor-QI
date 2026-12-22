"""Testes do Historical Market Replay Engine (P2)."""

from datetime import date

import pytest

from core.historical_replay.engine import ReplayClock, ReplayEngine
from core.point_in_time.manager import PointInTimeManager, PoliticaTemporal

_MISSING = object()


def _candle(data: date, fechamento: float, data_divulgacao=_MISSING, data_disponibilizacao=_MISSING) -> dict:
    if data_divulgacao is _MISSING:
        data_divulgacao = data
    if data_disponibilizacao is _MISSING:
        data_disponibilizacao = data
    return {
        "ticker": "ITUB4",
        "data": data,
        "fechamento": fechamento,
        "volume": 1000,
        "volume_financeiro": fechamento * 1000,
        "data_divulgacao": data_divulgacao,
        "data_disponibilizacao": data_disponibilizacao,
    }


@pytest.mark.unit
class TestReplayDeterminista:
    def test_replay_conclui_em_ordem_cronologica(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [
            _candle(date(2024, 1, 2), 10.0),
            _candle(date(2024, 1, 3), 11.0),
        ]
        resultado = engine.executar(candles)
        assert resultado.sucesso
        assert resultado.snapshot.posicao == 2
        assert len(resultado.snapshot.candles) == 2

    def test_replay_deterministico_mesma_ordem_mesma_quantidade(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 10.0), _candle(date(2024, 1, 3), 11.0)]
        r1 = engine.executar(candles)
        r2 = engine.executar(candles)
        assert r1.snapshot.posicao == r2.snapshot.posicao
        assert r1.snapshot.versao == r2.snapshot.versao

    def test_replay_bloqueia_dado_futuro(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 1))
        candles = [_candle(date(2024, 2, 1), 10.0)]
        resultado = engine.executar(candles)
        assert not resultado.sucesso
        assert resultado.tentativa_lookahead
        assert "Look-ahead" in resultado.mensagem

    def test_replay_bloqueia_dado_nao_divulgado(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 10.0, data_divulgacao=date(2024, 3, 1))]
        resultado = engine.executar(candles)
        assert not resultado.sucesso
        assert resultado.tentativa_lookahead

    def test_replay_strict_quarentena_sem_procedencia(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        engine.pit.politica = PoliticaTemporal.STRICT
        candles = [_candle(date(2024, 1, 2), 10.0, data_divulgacao=None, data_disponibilizacao=None)]
        resultado = engine.executar(candles)
        assert not resultado.sucesso
        assert resultado.tentativa_lookahead

    def test_snapshot_nao_contamina_futuro(self):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 10.0), _candle(date(2024, 3, 1), 12.0)]
        resultado = engine.executar(candles)
        assert resultado.sucesso
        assert resultado.snapshot.data == date(2024, 3, 1)
        assert resultado.snapshot.posicao == 2

    def test_checkpoint_e_retomada(self, tmp_path):
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 10.0), _candle(date(2024, 1, 3), 11.0)]
        resultado = engine.executar(candles)
        assert resultado.sucesso
        caminho = tmp_path / "checkpoint.json"
        engine.salvar_checkpoint(resultado.snapshot, caminho)
        carregado = ReplayEngine.retomar(caminho)
        assert carregado is not None
        assert carregado.posicao == 2
        assert carregado.data == date(2024, 1, 3)
        assert len(carregado.candles) == 2


@pytest.mark.integration
class TestReplayIntegracao:
    def test_replay_com_fonte_de_dados_checagem(self):
        """Smoke test de integração com PointInTimeManager."""
        engine = ReplayEngine(pit=PointInTimeManager(data_referencia=date(2024, 1, 1)))
        resultado = engine.executar([_candle(date(2024, 1, 2), 10.0, data_divulgacao=date(2024, 1, 2))])
        assert resultado.sucesso
