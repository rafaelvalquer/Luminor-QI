"""Testes para core/research/estatistica.py (V6 — Fase 2).

Testa funções estatísticas com dados sintéticos e reais (ITUB4).
"""
from __future__ import annotations

import math

import numpy as np
import pytest

from core.research.estatistica import (
    acf,
    adf_test,
    autocorrelacao,
    dfa,
    estatisticas_descritivas,
    hurst_exponent,
    ljung_box,
    max_drawdown,
    resumo_estatistico_completo,
    retornos_log,
    sharpe_ratio,
    teste_normalidade_jarque_bera,
    teste_normalidade_shapiro,
    variance_ratio,
    volatilidade_garman_klass,
    volatilidade_parkinson,
    volatilidade_realizada,
)


def test_retornos_log_basico():
    precos = np.array([100.0, 101.0, 102.0, 100.0])
    r = retornos_log(precos)
    assert len(r) == 3
    assert np.isclose(r[0], math.log(101.0 / 100.0))


def test_retornos_log_insuficiente():
    assert len(retornos_log(np.array([100.0]))) == 0
    assert len(retornos_log(np.array([]))) == 0


def test_estatisticas_descritivas():
    r = np.array([0.01, -0.02, 0.03, -0.01, 0.02, 0.0, -0.015, 0.025])
    d = estatisticas_descritivas(r)
    assert "media" in d
    assert "desvio_padrao" in d
    assert "assimetria" in d
    assert "curtose_excessiva" in d
    assert d["n"] == 8
    assert d["minimo"] == -0.02
    assert d["maximo"] == 0.03


def test_estatisticas_descritivas_vazio():
    d = estatisticas_descritivas(np.array([]))
    assert d == {}


def test_teste_normalidade_jarque_bera_normal():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=1000)
    res = teste_normalidade_jarque_bera(r)
    assert res["p_valor"] is not None
    assert res["normal"] is True


def test_teste_normalidade_jarque_bera_nao_normal():
    rng = np.random.default_rng(42)
    r = rng.standard_t(df=3, size=1000) * 0.01
    res = teste_normalidade_jarque_bera(r)
    assert res["p_valor"] is not None
    assert res["normal"] is False


def test_teste_normalidade_jarque_bera_insuficiente():
    res = teste_normalidade_jarque_bera(np.array([0.01, 0.02]))
    assert res["erro"] == "amostra_insuficiente"


def test_teste_normalidade_shapiro():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=100)
    res = teste_normalidade_shapiro(r)
    assert res["p_valor"] is not None
    assert res["normal"] is True


def test_autocorrelacao_lag1():
    r = np.array([0.01, 0.02, 0.01, 0.02, 0.01, 0.02])
    ac = autocorrelacao(r, lag=1)
    assert isinstance(ac, float)
    assert -1.0 <= ac <= 1.0


def test_acf_comprimento():
    r = np.random.default_rng(42).normal(0, 0.01, size=100)
    a = acf(r, max_lag=5)
    assert len(a) == 5


def test_ljung_box():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=200)
    res = ljung_box(r, lag=10)
    assert res["estatistica"] is not None
    assert res["p_valor"] is not None
    assert isinstance(res["autocorrelacionado"], bool)


def test_variance_ratio_random_walk():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=500)
    res = variance_ratio(r, k=2)
    assert res["vr"] is not None
    # Random walk: VR próximo de 1
    assert 0.5 < res["vr"] < 1.5


def test_variance_ratio_tendencia():
    # Série com tendência (momentum)
    r = np.array([0.01] * 100 + [-0.01] * 100)
    res = variance_ratio(r, k=5)
    assert res["vr"] is not None


def test_adf_estacionaria():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=500)
    res = adf_test(r)
    assert res["estatistica"] is not None
    assert res["p_valor"] is not None
    # Série de retornos deve ser estacionária
    assert res["estacionaria"] is True


def test_hurst_random_walk():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=500)
    h = hurst_exponent(r)
    assert 0.0 <= h <= 1.0
    # Random walk: H próximo de 0.5, mas R/S pode ter viés em amostras finitas
    assert 0.2 < h < 0.9


def test_dfa_random_walk():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=500)
    alpha = dfa(r)
    assert 0.0 <= alpha <= 1.5


def test_volatilidade_realizada():
    r = np.array([0.01, -0.02, 0.03, -0.01, 0.02, 0.0, -0.015, 0.025, 0.01, -0.005])
    vol = volatilidade_realizada(r, janela=5)
    assert len(vol) == 6
    assert all(v >= 0 for v in vol)


def test_volatilidade_parkinson():
    high = np.array([101.0, 102.0, 103.0])
    low = np.array([99.0, 100.0, 101.0])
    vol = volatilidade_parkinson(high, low)
    assert vol > 0


def test_volatilidade_garman_klass():
    o = np.array([100.0, 101.0])
    h = np.array([102.0, 103.0])
    l = np.array([99.0, 100.0])
    c = np.array([101.0, 102.0])
    vol = volatilidade_garman_klass(o, h, l, c)
    assert vol >= 0


def test_sharpe_ratio():
    r = np.array([0.01, 0.02, -0.01, 0.03, 0.0])
    s = sharpe_ratio(r)
    assert isinstance(s, float)


def test_max_drawdown():
    eq = np.array([100.0, 105.0, 103.0, 110.0, 108.0])
    mdd = max_drawdown(eq)
    assert mdd <= 0
    assert mdd > -1.0


def test_resumo_estatistico_completo():
    rng = np.random.default_rng(42)
    r = rng.normal(0, 0.01, size=300)
    res = resumo_estatistico_completo(r)
    assert "descritivas" in res
    assert "normalidade_jb" in res
    assert "acf" in res
    assert "ljung_box" in res
    assert "variance_ratio_k2" in res
    assert "variance_ratio_k5" in res
    assert "variance_ratio_k10" in res
    assert "adf" in res
    assert "hurst" in res
    assert "dfa" in res
    assert "sharpe" in res


def test_resumo_com_dados_reais_itub4():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2022)
    precos = np.array([c.fechamento for c in candles])
    retornos = retornos_log(precos)
    res = resumo_estatistico_completo(retornos)
    assert res["descritivas"]["n"] > 100
    assert res["normalidade_jb"]["p_valor"] is not None
    assert res["hurst"] is not None
    assert 0.0 <= res["hurst"] <= 1.0
    assert res["variance_ratio_k2"]["vr"] is not None
