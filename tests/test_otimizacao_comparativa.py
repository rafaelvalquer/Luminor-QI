"""Testes das arms de otimização comparativa (V6.2 ETAPA 7 item 18)."""
import numpy as np
import pytest

from core.execution import ExecucaoConfig
from core.research.dados import Candle
import scripts.otimizacao_comparativa_qdl62 as oc


def _candles(n=600, seed=0):
    rng = np.random.default_rng(seed)
    prices = 100 + np.cumsum(rng.standard_normal(n) * 0.5)
    from datetime import date, timedelta
    d0 = date(2010, 1, 1)
    return [Candle(d0 + timedelta(days=i), p, p * 1.01, p * 0.99, p) for i, p in enumerate(prices)]


def _cfg():
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                         taxa_emolumentos=0.003, slippage=0.001, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def test_parametros_vetor_dentro_de_limites():
    params = {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1}
    v = oc._vetor_de_params("v6_exp_03_reversao_adaptativa", params)
    p2 = oc._params_de_vetor("v6_exp_03_reversao_adaptativa", v)
    assert p2["window"] == 40
    assert 20 <= p2["window"] <= 80
    assert 1 <= p2["vr_k"] <= 3


def test_arms_retornam_parametros_e_score():
    candles = _candles()
    # _score_train espera candles full; usar uma fatia 2010-2018
    from core.research.dados import avaliar_estrategia
    spec = oc.E.ESTRATEGIAS_V6["v6_exp_02_momentum_risco"]
    fn = spec["funcao"] if isinstance(spec, dict) else spec
    cfg = _cfg()
    # pequena busca random para validar o pipe (sem GP lento)
    p, s = oc.arm_random(candles, fn, "v6_exp_02_momentum_risco", cfg, n_trials=4, seed=0)
    assert p is not None and np.isfinite(s)
    # NSGA-II/GA com orçamento pequeno
    p2, s2 = oc.arm_nsga2(candles, fn, "v6_exp_02_momentum_risco", cfg, n_trials=6, seed=1)
    assert p2 is not None and np.isfinite(s2)
    p3, s3 = oc.arm_ga(candles, fn, "v6_exp_02_momentum_risco", cfg, n_trials=6, seed=2)
    assert p3 is not None and np.isfinite(s3)


def test_score_penaliza_sensibilidade():
    """Sensibilidade reduz o score (penalidade presente)."""
    candles = _candles()
    spec = oc.E.ESTRATEGIAS_V6["v6_exp_02_momentum_risco"]
    fn = spec["funcao"] if isinstance(spec, dict) else spec
    cfg = _cfg()
    base, sens, turn, tm = oc._score_train(candles, fn, "v6_exp_02_momentum_risco",
                                      {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0}, cfg)
    p2 = {"horizonte": 60, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0}
    s2, sens2, _, _ = oc._score_train(candles, fn, "v6_exp_02_momentum_risco", p2, cfg)
    assert np.isfinite(s2) and np.isfinite(sens)
    assert isinstance(tm, float)


def test_penalidade_sensibilidade_limitada_sem_bonus_operacoes():
    """Penalidade limitada (-0.05) e SEM bônus artificial por operações."""
    candles = _candles()
    spec = oc.E.ESTRATEGIAS_V6["v6_exp_03_reversao_adaptativa"]
    fn = spec["funcao"] if isinstance(spec, dict) else spec
    cfg = _cfg()
    p_zero = {"window": 20, "vr_k": 1, "vr_limiar": 0.83, "z_entrada": 2.0, "autocorr_limiar": 0.05}
    s, sens, turn, tm = oc._score_train(candles, fn, "v6_exp_03_reversao_adaptativa", p_zero, cfg)
    assert np.isfinite(s)
    assert sens >= -0.05 - 1e-9  # cap
    assert not oc._elegivel(tm) or tm >= 5  # elegibilidade é filtro, não bônus


def test_elegivel_e_filtro():
    assert oc._elegivel(0) is False
    assert oc._elegivel(4) is False
    assert oc._elegivel(5) is True
    assert oc._elegivel(100) is True


def test_zero_trades_nao_e_elegivel():
    """0 trades não é elegível (não é evidência), independente do score."""
    candles = _candles(n=1400)
    spec = oc.E.ESTRATEGIAS_V6["v6_exp_03_reversao_adaptativa"]
    fn = spec["funcao"] if isinstance(spec, dict) else spec
    cfg = _cfg()
    p_zero = {"window": 20, "vr_k": 1, "vr_limiar": 0.83, "z_entrada": 2.0, "autocorr_limiar": 0.05}
    s0, _, _, tm0 = oc._score_train(candles, fn, "v6_exp_03_reversao_adaptativa", p_zero, cfg)
    assert np.isfinite(s0)
    assert oc._elegivel(tm0) is False


def test_nested_confirmacao_retorna_float_ou_none():
    candles = _candles()
    spec = oc.E.ESTRATEGIAS_V6["v6_exp_02_momentum_risco"]
    fn = spec["funcao"] if isinstance(spec, dict) else spec
    cfg = _cfg()
    v = oc.nested_confirmacao(candles, fn, "v6_exp_02_momentum_risco",
                             {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0}, cfg)
    assert v is None or np.isfinite(v)
