"""Testes de CSCV/PBO/DSR/stationary bootstrap (ETAPA 18)."""
import numpy as np
import pytest

from core.research.validacao_avancada import (cscv, pbo, deflated_sharpe_ratio,
    stationary_bootstrap_sharpe_ci)


def _matrix(n_strat=5, T=500, seed=0):
    rng = np.random.default_rng(seed)
    cols = [rng.normal(0, 0.01, T) for _ in range(n_strat)]
    cols[0] = 0.0008 + cols[0]  # uma com leve media positiva
    return np.column_stack(cols)


def test_cscv_estrutura():
    r = cscv(_matrix(), n_splits=10)
    assert "n_combinacoes" in r and "pbo_estimado" in r
    assert r["n_combinacoes"] > 0
    assert 0.0 <= r["pbo_estimado"] <= 1.0


def test_cscv_poucos_dados_erro():
    r = cscv(np.random.default_rng(0).normal(size=(8, 3)), n_splits=10)  # T < 2*n_splits
    assert "erro" in r
    r2 = cscv(_matrix(n_strat=1, T=200), n_splits=10)  # N < 2
    assert "erro" in r2


def test_pbo_wrapper():
    r = pbo(_matrix(), n_splits=8)
    assert "pbo" in r
    assert np.isfinite(r["pbo"]) or r["pbo"] != r["pbo"]  # nan ou valor


def test_dsr_defla():
    rng = np.random.default_rng(1)
    good = 0.0008 + rng.normal(0, 0.01, 600)
    out = deflated_sharpe_ratio(good, n_strategias_testeadas=50)
    assert "dsr" in out and "sharpe" in out
    # com muitas estrategias testadas, o DSR tende a ser mais baixo que o Sharpe
    assert out["dsr"] <= out["sharpe"] + 1e-9


def test_dsr_curta_erro():
    out = deflated_sharpe_ratio([0.01, 0.02], n_strategias_testeadas=2)
    assert "erro" in out


def test_stationary_bootstrap_ci():
    rng = np.random.default_rng(2)
    r = 0.0005 + rng.normal(0, 0.01, 400)
    out = stationary_bootstrap_sharpe_ci(r, expected_block=10, n_bootstrap=300)
    assert "ic_inferior" in out and "ic_superior" in out
    assert out["ic_inferior"] < out["ic_superior"]
    assert out["sharpe"] == pytest.approx(np.mean(r)/np.std(r, ddof=1)*np.sqrt(252), rel=1e-6)


def test_stationary_bootstrap_curta():
    out = stationary_bootstrap_sharpe_ci([0.01]*50, expected_block=10, n_bootstrap=100)
    assert "erro" in out or "ic_inferior" in out
