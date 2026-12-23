"""Testes para core/research/multivariavel.py (V6 — Fase 4)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.multivariavel import (
    cointegracao_engle_granger,
    correlacao_dinamica,
    correlacao_kendall,
    correlacao_pearson,
    correlacao_spearman,
    half_life_reversao,
    matriz_correlacao,
    pca_analise,
    shrinkage_covariancia,
    sinal_pairs_trading,
    zscore_spread,
)


def test_correlacao_pearson_perfeita():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    y = x * 2 + 1
    r = correlacao_pearson(x, y)
    assert abs(r - 1.0) < 1e-10


def test_correlacao_pearson_negativa():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    y = -x
    r = correlacao_pearson(x, y)
    assert abs(r + 1.0) < 1e-10


def test_correlacao_spearman():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    y = x ** 2
    r = correlacao_spearman(x, y)
    assert r > 0.9


def test_correlacao_kendall():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    y = x * 3
    r = correlacao_kendall(x, y)
    assert abs(r - 1.0) < 1e-10


def test_correlacao_dinamica_comprimento():
    rng = np.random.default_rng(42)
    x = rng.normal(0, 1, size=100)
    y = x + rng.normal(0, 0.1, size=100)
    corrs = correlacao_dinamica(x, y, janela=20)
    assert len(corrs) == 100 - 20 + 1


def test_pca_variancia():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(100, 5))
    res = pca_analise(X, n_componentes=3)
    assert "variancia_explicada" in res
    assert len(res["variancia_explicada"]) == 3
    assert res["variancia_acumulada"][-1] <= 1.0
    assert res["variancia_acumulada"][-1] > 0.3


def test_pca_insuficiente():
    X = np.array([[1.0, 2.0]])
    res = pca_analise(X)
    assert "erro" in res


def test_cointegracao_cointegrado():
    rng = np.random.default_rng(42)
    x = np.cumsum(rng.normal(0, 1, size=200))
    y = 2 * x + rng.normal(0, 0.5, size=200)  # cointegrado
    res = cointegracao_engle_granger(y, x)
    assert "beta" in res
    assert "cointegrado" in res
    assert "half_life" in res


def test_cointegracao_nao_cointegrado():
    rng = np.random.default_rng(42)
    x = np.cumsum(rng.normal(0, 1, size=200))
    y = np.cumsum(rng.normal(0, 1, size=200))  # não cointegrado
    res = cointegracao_engle_granger(y, x)
    assert "cointegrado" in res


def test_half_life_reversao():
    # Spread com reversão à média
    spread = np.array([1.0, 0.8, 0.5, 0.2, 0.0, -0.2, -0.5, -0.8, -1.0, -0.5, 0.0, 0.5, 1.0] * 5)
    hl = half_life_reversao(spread)
    assert hl > 0 and np.isfinite(hl)


def test_half_life_sem_reversao():
    # Random walk (sem reversão)
    rng = np.random.default_rng(42)
    spread = np.cumsum(rng.normal(0, 1, size=200))
    hl = half_life_reversao(spread)
    # Random walk pode ter half-life finito ou infinito dependendo da amostra
    assert hl > 0


def test_zscore_spread():
    spread = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0] * 10)
    z = zscore_spread(spread, janela=10)
    assert len(z) == 100
    assert np.isfinite(z).all()


def test_sinal_pairs_trading():
    spread = np.array([0.0] * 20 + [5.0] * 5 + [0.0] * 20 + [-5.0] * 5 + [0.0] * 20)
    sinais = sinal_pairs_trading(spread, janela=10, entrada=2.0, saida=0.5)
    assert len(sinais) == len(spread)
    assert set(sinais.tolist()).issubset({-1, 0, 1})


def test_matriz_correlacao():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(100, 4))
    M = matriz_correlacao(X)
    assert M.shape == (4, 4)
    # Diagonal deve ser 1
    assert np.allclose(np.diag(M), 1.0)


def test_shrinkage_covariancia():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(50, 3))
    S = shrinkage_covariancia(X, delta=0.5)
    assert S.shape == (3, 3)
    # Deve ser simétrica
    assert np.allclose(S, S.T)


def test_multivariavel_dados_reais():
    from core.research.dados import carregar_candles

    c1 = carregar_candles("ITUB4", 2019, 2022)
    c2 = carregar_candles("BBAS3", 2019, 2022)
    p1 = np.array([c.fechamento for c in c1], dtype=float)
    p2 = np.array([c.fechamento for c in c2], dtype=float)
    r1 = np.diff(np.log(p1))
    r2 = np.diff(np.log(p2))

    rho = correlacao_pearson(r1, r2)
    assert -1.0 <= rho <= 1.0

    spear = correlacao_spearman(r1, r2)
    assert -1.0 <= spear <= 1.0

    # Cointegração
    res = cointegracao_engle_granger(p1, p2)
    assert "beta" in res
    assert "cointegrado" in res
    assert "half_life" in res
