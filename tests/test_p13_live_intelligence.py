"""Testes do Live Market Intelligence Engine (P13)."""

from datetime import datetime, timedelta

from core.live_market_intelligence import (
    Recomendacao,
    calcular_features,
    painel_de_snapshots,
)


def _serie_alta(n: int, inicio: datetime) -> list[tuple[datetime, float]]:
    return [(inicio + timedelta(hours=i), 100 + i * 1.0) for i in range(n)]


def _serie_baixa(n: int, inicio: datetime) -> list[tuple[datetime, float]]:
    return [(inicio + timedelta(hours=i), 200 - i * 1.0) for i in range(n)]


def test_calcular_features_causal_descarta_futuro():
    agora = datetime(2024, 1, 2, 23, 0)
    # Série de 20 pontos ao longo do dia 02/01 (00:00..19:00) + 1 futuro (03/01)
    serie = [(datetime(2024, 1, 2, 0, 0) + timedelta(hours=i), 100 + i * 1.0) for i in range(20)]
    serie.append((datetime(2024, 1, 3, 0, 0), 10000.0))  # futuro
    feats = calcular_features(serie, agora=agora, window=10)
    assert feats is not None
    # O futuro não deve estar incluído (20 pontos, não 21)
    assert feats.n_precoes == 20


def test_tendencia_alta():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie_alta(20, datetime(2024, 1, 2, 0, 0))
    feats = calcular_features(serie, agora=agora, window=10)
    assert feats is not None
    assert feats.tendencia == "alta"
    assert feats.media_movel is not None and feats.ultimo_preco > feats.media_movel


def test_tendencia_baixa():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie_baixa(20, datetime(2024, 1, 2, 0, 0))
    feats = calcular_features(serie, agora=agora, window=10)
    assert feats is not None
    assert feats.tendencia == "baixa"


def test_painel_score_em_intervalo():
    agora = datetime(2024, 1, 2, 12, 0)
    serie = _serie_alta(30, datetime(2024, 1, 2, 8, 0))
    painel = painel_de_snapshots(serie, ticker="A", agora=agora)
    assert painel is not None
    assert -1.0 <= painel.score <= 1.0
    assert 0.0 <= painel.confianca <= 1.0
    assert painel.recomendacao in Recomendacao


def test_painel_tendencia_alta_recomendacao_compra():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie_alta(50, datetime(2024, 1, 2, 0, 0))
    painel = painel_de_snapshots(serie, ticker="A", agora=agora, limiar_score=0.3)
    assert painel is not None
    assert painel.recomendacao == Recomendacao.COMPRA
    assert painel.score > 0


def test_painel_tendencia_baixa_recomendacao_ventilar():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie_baixa(50, datetime(2024, 1, 2, 0, 0))
    painel = painel_de_snapshots(serie, ticker="A", agora=agora, limiar_score=0.3)
    assert painel is not None
    assert painel.recomendacao == Recomendacao.VENTILAR
    assert painel.score < 0


def test_painel_advertencia_nao_e_operacao_real():
    agora = datetime(2024, 1, 2, 12, 0)
    serie = _serie_alta(30, datetime(2024, 1, 2, 8, 0))
    painel = painel_de_snapshots(serie, ticker="A", agora=agora)
    assert painel is not None
    assert "não é ordem de operação real" in painel.advertencia


def test_painel_sem_dados_antes_de_agora():
    agora = datetime(2024, 1, 5, 12, 0)
    # Todos os pontos depois de agora
    serie = [(agora + timedelta(hours=i), 100.0 + i) for i in range(5)]
    painel = painel_de_snapshots(serie, ticker="A", agora=agora)
    assert painel is None  # sem dados válidos até agora


def test_gerar_painel_componentes_explicativos():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie_alta(30, datetime(2024, 1, 2, 0, 0))
    painel = painel_de_snapshots(serie, ticker="A", agora=agora)
    assert painel is not None
    # Componentes explicativos presentes
    assert "tendencia" in painel.componentes
    assert "risco_normalizado" in painel.componentes
    assert painel.componentes["tendencia"] == 1.0  # alta


def test_gerar_painel_volatilidade_alta_reduz_score():
    """Volatilidade alta penaliza o score (componente de risco)."""
    agora = datetime(2024, 1, 2, 12, 0)
    # Tendência alta mas com ruído grande
    import numpy as np

    rng = np.random.default_rng(0)
    rets = rng.normal(0.001, 0.05, size=40)  # alta volatilidade
    precos = 100 * np.exp(np.cumsum(rets))
    serie = [(agora - timedelta(hours=len(precos) - i - 1), float(p)) for i, p in enumerate(precos)]
    p_base = painel_de_snapshots(serie, ticker="A", agora=agora, volatilidade_referencia=0.01)
    p_bassa = painel_de_snapshots(serie, ticker="A", agora=agora, volatilidade_referencia=0.10)
    assert p_base is not None and p_bassa is not None
    # Com referência de vol menor, o risco normalizado é maior → score tende a ser menor
    assert p_base.score <= p_bassa.score + 1e-9
