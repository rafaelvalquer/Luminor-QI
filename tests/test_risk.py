"""Testes para core/research/risk.py (V6 — Fase 8)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.risk import (
    black_litterman,
    cvar_optimization,
    equal_risk_contribution,
    fixed_fractional,
    fractional_kelly,
    hierarchical_risk_parity,
    mean_variance_optimization,
    metricas_portfolio,
    minimum_variance,
    risk_parity,
    volatility_targeting,
)


def test_fixed_fractional():
    qtd = fixed_fractional(capital=100000, risco_por_trade=0.01, preco_entrada=50.0, stop_loss=48.0)
    assert qtd == 500  # 100000*0.01=1000, 1000/2=500
    assert qtd > 0


def test_fixed_fractional_zero_risco():
    qtd = fixed_fractional(capital=100000, risco_por_trade=0.01, preco_entrada=50.0, stop_loss=50.0)
    assert qtd == 0


def test_volatility_targeting():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=100)
    fator = volatility_targeting(r, vol_alvo=0.15, janela=20)
    assert fator > 0
    assert fator <= 2.0


def test_fractional_kelly():
    f = fractional_kelly(prob_ganho=0.6, ganho_medio=0.05, perda_media=0.03, fracao=0.25)
    assert f > 0
    assert f <= 0.25


def test_fractional_kelly_invalido():
    f = fractional_kelly(prob_ganho=0.0, ganho_medio=0.05, perda_media=0.03)
    assert f == 0.0
    f = fractional_kelly(prob_ganho=0.6, ganho_medio=0.0, perda_media=0.03)
    assert f == 0.0


def test_risk_parity():
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    w = risk_parity(np.array([0.5, 0.5]), cov)
    assert len(w) == 2
    assert abs(sum(w) - 1.0) < 1e-10
    # Ativo com menor vol deve ter maior peso
    assert w[0] > w[1]


def test_equal_risk_contribution():
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    w = equal_risk_contribution(cov)
    assert len(w) == 2
    assert abs(sum(w) - 1.0) < 1e-6
    assert all(w > 0)


def test_minimum_variance():
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    w = minimum_variance(cov)
    assert len(w) == 2
    assert abs(sum(w) - 1.0) < 1e-6
    # Min var deve favorecer ativo com menor vol
    assert w[0] > w[1]


def test_mean_variance_optimization():
    mu = np.array([0.10, 0.05])
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    w = mean_variance_optimization(mu, cov, lambda_risco=1.0)
    assert len(w) == 2
    assert abs(sum(w) - 1.0) < 1e-6


def test_hierarchical_risk_parity():
    rng = np.random.default_rng(42)
    cov = np.eye(4) * 0.04 + rng.normal(0, 0.005, size=(4, 4))
    cov = cov @ cov.T  # garantir PSD
    w = hierarchical_risk_parity(cov)
    assert len(w) == 4
    assert abs(sum(w) - 1.0) < 1e-6
    assert all(w >= 0)


def test_cvar_optimization():
    rng = np.random.default_rng(42)
    R = rng.normal(0, 0.01, size=(100, 3))
    w = cvar_optimization(R, alpha=0.05)
    assert len(w) == 3
    assert abs(sum(w) - 1.0) < 1e-6
    assert all(w >= 0)


def test_black_litterman_sem_views():
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    mu = black_litterman(cov, np.array([0.05, 0.03]))
    assert len(mu) == 2


def test_black_litterman_com_views():
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    views = [{"ativos": [0], "retorno": 0.10, "confianca": 0.8}]
    mu = black_litterman(cov, np.array([0.05, 0.03]), views=views)
    assert len(mu) == 2
    # View deve aumentar retorno esperado do ativo 0
    assert mu[0] > 0.05


def test_metricas_portfolio():
    rng = np.random.default_rng(42)
    R = rng.normal(0, 0.01, size=(100, 3))
    w = np.array([0.4, 0.3, 0.3])
    m = metricas_portfolio(w, R)
    assert "retorno_medio" in m
    assert "volatilidade" in m
    assert "sharpe" in m
    assert "herfindahl" in m


def test_risk_dados_reais_itub4_bbdc4():
    from core.research.dados import carregar_candles

    c1 = carregar_candles("ITUB4", 2019, 2022)
    c2 = carregar_candles("BBDC4", 2019, 2022)
    p1 = np.array([c.fechamento for c in c1], dtype=float)
    p2 = np.array([c.fechamento for c in c2], dtype=float)
    r1 = np.diff(np.log(p1))
    r2 = np.diff(np.log(p2))
    n = min(len(r1), len(r2))

    R = np.column_stack([r1[:n], r2[:n]])
    cov = np.cov(R, rowvar=False)

    w_mv = mean_variance_optimization(np.mean(R, axis=0), cov)
    assert len(w_mv) == 2
    assert abs(sum(w_mv) - 1.0) < 1e-6

    w_hrp = hierarchical_risk_parity(cov)
    assert len(w_hrp) == 2
    assert abs(sum(w_hrp) - 1.0) < 1e-6

    m = metricas_portfolio(w_mv, R)
    assert m["sharpe"] is not None
