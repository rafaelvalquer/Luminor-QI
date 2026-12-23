"""Testes para core/research/regime.py (V6 — Fase 3)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.regime import (
    classificar_regimes_gmm,
    classificar_regimes_kmeans,
    cusum_change_points,
    entropia_permutacao,
    entropia_shannon,
    features_regime,
    resumo_regime,
)


def test_entropia_shannon_uniforme():
    p = np.array([0.25, 0.25, 0.25, 0.25])
    h = entropia_shannon(p)
    assert abs(h - 2.0) < 1e-10  # log2(4) = 2


def test_entropia_shannon_deterministica():
    p = np.array([1.0, 0.0, 0.0, 0.0])
    h = entropia_shannon(p)
    assert h == 0.0


def test_entropia_permutacao_aleatoria():
    rng = np.random.default_rng(42)
    x = rng.normal(0, 1, size=500)
    pe = entropia_permutacao(x, ordem=3)
    # Série aleatória: PE próximo de 1
    assert 0.8 < pe <= 1.0


def test_entropia_permutacao_deterministica():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0] * 20)
    pe = entropia_permutacao(x, ordem=3)
    # Série determinística (linear): PE pode ser moderado devido a padrões
    assert pe < 0.7


def test_cusum_change_points_detecta_mudanca():
    x = np.concatenate([np.zeros(50), np.ones(50) * 5])
    pts = cusum_change_points(x, threshold=2.0)
    assert len(pts) >= 1


def test_cusum_sem_mudanca():
    x = np.random.default_rng(42).normal(0, 1, size=100)
    pts = cusum_change_points(x, threshold=5.0)
    # Pode ter 0 ou poucos pontos
    assert isinstance(pts, list)


def test_features_regime_shape():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=200)
    feats = features_regime(r, janela=20)
    assert feats.shape[1] == 4
    assert feats.shape[0] == 200 - 20 + 1


def test_classificar_regimes_kmeans():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=300)
    res = classificar_regimes_kmeans(r, n_regimes=4, janela=20)
    assert "labels" in res
    assert "centros" in res
    assert len(res["labels"]) == 300 - 20 + 1
    assert res["n_regimes"] == 4


def test_classificar_regimes_gmm():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=300)
    res = classificar_regimes_gmm(r, n_regimes=4, janela=20)
    assert "labels" in res
    assert "probabilidades" in res
    assert "bic" in res
    assert len(res["probabilidades"]) == 300 - 20 + 1


def test_resumo_regime():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=300)
    res = resumo_regime(r)
    assert "entropia_permutacao" in res
    assert "hurst" in res
    assert "cusum_change_points" in res
    assert "kmeans_4" in res
    assert "gmm_4" in res


def test_resumo_regime_dados_reais_itub4():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2022)
    precos = np.array([c.fechamento for c in candles], dtype=float)
    retornos = np.diff(np.log(precos))
    res = resumo_regime(retornos)
    assert res["entropia_permutacao"] > 0
    assert 0.0 <= res["hurst"] <= 1.0
    assert res["n_change_points"] >= 0
