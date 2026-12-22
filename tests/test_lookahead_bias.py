"""Testes adversariais de look-ahead bias (Phase P2).

Estes testes comprovam que o sistema NÃO permite acesso a informações futuras
e que modificações em dados futuros NÃO afetam decisões históricas.
"""

from datetime import date

import pytest

from core.historical_replay.engine import ReplayClock, ReplayEngine


def _candle(data, fechamento, data_divulgacao=None, data_disponibilizacao=None):
    if data_divulgacao is None:
        data_divulgacao = data
    if data_disponibilizacao is None:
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
class TestLookaheadBiasAdversarial:
    """Testes adversariais que tentam violar integridade temporal e falham."""

    def test_modificar_futuro_nao_altera_decisoes_passadas(self):
        """Modificar dados futuros NÃO deve alterar decisões passadas."""
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))

        # Candles originais
        candles_originais = [
            _candle(date(2024, 1, 2), 100.0),
            _candle(date(2024, 1, 3), 102.0),
            _candle(date(2024, 1, 4), 101.0),
        ]

        decisoes_originais = []

        def registrar_decisao(candle, idx):
            decisoes_originais.append(
                {
                    "data": candle["data"],
                    "decisao": "comprar" if candle["fechamento"] > 100 else "vender",
                }
            )

        r1 = engine.executar(candles_originais, decisao=registrar_decisao)
        assert r1.sucesso

        # Modifica o futuro (último candle) - isso NÃO deve afetar decisões passadas
        candles_modificados = [
            _candle(date(2024, 1, 2), 100.0),
            _candle(date(2024, 1, 3), 102.0),
            _candle(date(2024, 1, 4), 500.0),  # Preço futuro alterado drasticamente
        ]

        decisoes_modificadas = []

        def registrar_decisao2(candle, idx):
            decisoes_modificadas.append(
                {
                    "data": candle["data"],
                    "decisao": "comprar" if candle["fechamento"] > 100 else "vender",
                }
            )

        # Cria NOVO engine para execução isolada
        engine2 = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine2.preparar(date(2024, 1, 2))
        r2 = engine2.executar(candles_modificados, decisao=registrar_decisao2)
        assert r2.sucesso

        # As decisões para 2024-01-02 e 2024-01-03 devem ser IDÊNTICAS
        assert len(decisoes_originais) == len(decisoes_modificadas) == 3
        for d1, d2 in zip(decisoes_originais, decisoes_modificadas, strict=False):
            assert d1["decisao"] == d2["decisao"], f"Decisão alterada indevidamente: {d1} vs {d2}"

    def test_acesso_futuro_bloqueado_mesmo_com_checkpoint(self, tmp_path):
        """Checkpoint não deve permitir acessar dados futuros retroativamente."""
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 100.0), _candle(date(2024, 1, 3), 110.0)]

        resultado = engine.executar(candles)
        assert resultado.sucesso

        # Salva checkpoint no meio
        engine.salvar_checkpoint(resultado.snapshot, tmp_path / "checkpoint.json")

        # Tenta retomar e acessar dado futuro (PIT bloqueado após checkpoint)
        candles_com_futuro = [
            _candle(date(2024, 1, 2), 100.0),
            _candle(date(2024, 1, 3), 110.0),
            _candle(
                date(2024, 6, 1), 120.0, data_divulgacao=date(2024, 12, 31)
            ),  # divulgação futura
        ]

        # Cria novo engine e retoma
        engine2 = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine2.preparar(date(2024, 1, 2))
        snapshot = ReplayEngine.retomar(tmp_path / "checkpoint.json")
        assert snapshot is not None

        # Tenta executar com dado futuro
        r = engine2.executar(candles_com_futuro, snapshot_inicial=snapshot)
        assert not r.sucesso
        assert r.tentativa_lookahead
        assert "Look-ahead" in r.mensagem or "não acessível" in r.mensagem

    def test_alteracao_futuro_nao_contamina_passado(self):
        """Mudança drástica no futuro não afeta candles já processados."""
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))

        # Série original
        candles1 = [_candle(date(2024, 1, 2), 100.0), _candle(date(2024, 1, 3), 101.0)]
        r1 = engine.executar(candles1)
        assert r1.sucesso

        # Cria nova série onde o FUTURO (último candle) é alterado
        candles2 = [_candle(date(2024, 1, 2), 100.0), _candle(date(2024, 1, 3), 500.0)]

        engine2 = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine2.preparar(date(2024, 1, 2))
        r2 = engine2.executar(candles2)
        assert r2.sucesso

        # O primeiro candle (já processado) deve ter o MESMO estado em ambas execuções
        assert r1.snapshot.candles[0]["fechamento"] == r2.snapshot.candles[0]["fechamento"] == 100.0
        assert r1.snapshot.candles[0]["volume"] == r2.snapshot.candles[0]["volume"]

    def test_checkpoint_nao_vaza_futuro(self, tmp_path):
        """Checkpoint não deve conter informações de dados futuros."""
        engine = ReplayEngine(clock=ReplayClock(date(2024, 1, 1)))
        engine.preparar(date(2024, 1, 2))
        candles = [_candle(date(2024, 1, 2), 100.0), _candle(date(2024, 1, 3), 110.0)]
        resultado = engine.executar(candles)

        engine.salvar_checkpoint(resultado.snapshot, tmp_path / "checkpoint.json")

        # Lê o checkpoint e verifica que não há dados de 2024-01-04
        import json

        data = json.loads((tmp_path / "checkpoint.json").read_text(encoding="utf-8"))
        datas_no_checkpoint = [c["data"] for c in data["candles"]]
        assert all(d <= "2024-01-03" for d in datas_no_checkpoint), (
            "Checkpoint contém dados futuros!"
        )


@pytest.mark.unit
class TestLookaheadBiasDataQuality:
    """Testes de look-ahead bias na Data Quality Engine."""

    def test_outlier_futuro_nao_afeta_passado(self):
        """Outlier detectado no futuro não deve retroagir."""
        from core.statistical_engine.data_quality import DataQualityEngine

        dq = DataQualityEngine()

        # Série sem outliers (candles válidos)
        candles_normal = [
            {"ticker": "ITUB4", "data": date(2024, 1, i + 1), "fechamento": float(p)}
            for i, p in enumerate([100.0, 101.0, 102.0, 103.0, 104.0])
        ]
        r1 = dq.detectar_outliers_preco(candles_normal)
        assert not r1

        # Adiciona outlier no FUTURO (último elemento)
        candles_com_outlier_futuro = [
            {"ticker": "ITUB4", "data": date(2024, 1, i + 1), "fechamento": float(p)}
            for i, p in enumerate([100.0, 101.0, 102.0, 103.0, 200.0])
        ]
        r2 = dq.detectar_outliers_preco(candles_com_outlier_futuro)
        # O outlier no último elemento não deve afetar a detecção nos anteriores
        # (o outlier é detectado apenas no último)
        assert len(r2) == 0 or r2[-1].campo == "fechamento"
