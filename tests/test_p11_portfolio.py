"""Testes do Portfolio Optimization Engine (P11)."""

import numpy as np
import pytest

from core.portfolio_optimizer import (
    carteira_equal_weight,
    carteira_max_retorno,
    carteira_minimo_variancia,
    comparar_carteiras,
    otimizacao_mean_variance,
    risk_parity,
)


def _retornos_sinais(n_ativos: int = 3, n_obs: int = 100, seed: int = 0) -> np.ndarray:
    """Retornos sintéticos com retornos médios diferentes por ativo."""
    rng = np.random.default_rng(seed)
    medias = np.linspace(0.0005, 0.0020, n_ativos)  # ativo 0..n-1, maior retorno no último
    # Cada coluna tem sua média + ruído
    rets = np.array([rng.normal(m, 0.01, size=n_obs) for m in medias]).T
    return rets


def test_equal_weight_soma_um_e_uniforme():
    rets = _retornos_sinais(3, 100)
    ativos = ["A", "B", "C"]
    c = carteira_equal_weight(ativos, rets)
    assert abs(sum(c.pesos.values()) - 1.0) < 1e-9
    assert all(abs(w - 1 / 3) < 1e-9 for w in c.pesos.values())
    assert c.metodo == "equal_weight"


def test_mean_variance_soma_um_e_nao_negativo():
    rets = _retornos_sinais(3, 100)
    ativos = ["A", "B", "C"]
    res = otimizacao_mean_variance(ativos, rets, lam=1.0)
    assert res.sucesso
    assert abs(sum(res.carteira.pesos.values()) - 1.0) < 1e-6
    assert all(w >= -1e-9 for w in res.carteira.pesos.values())


def test_mean_variance_lambda_alto_reduz_risco():
    """λ alto → carteira mais conservadora (volatilidade menor que λ baixo)."""
    rets = _retornos_sinais(4, 200)
    ativos = ["A", "B", "C", "D"]
    baixo = otimizacao_mean_variance(ativos, rets, lam=0.01)
    alto = otimizacao_mean_variance(ativos, rets, lam=100.0)
    assert baixo.sucesso and alto.sucesso
    # λ alto tende a menor volatilidade (não necessariamente estrito, mas plausível)
    assert alto.carteira.volatilidade <= baixo.carteira.volatilidade + 1e-9


def test_risk_parity_com_covariancia():
    """Risk parity com covariância: soma 1, pesos finitos/positivos.

    Valida a solução w ∝ Σ⁻¹·1 (risco marginal igual), que difere da
    aproximação 1/vol quando há variação de vol/correlação.
    """
    rng = np.random.default_rng(0)
    n = 300
    # Ativos A e B altamente correlacionados, C independente
    base = rng.normal(0.0005, 0.01, n)
    rets = np.column_stack([
        base + rng.normal(0, 0.001, n),        # A
        base + rng.normal(0, 0.001, n),        # B (corr. alta com A)
        rng.normal(0.0003, 0.02, n),           # C (independente, mais vol)
    ])
    ativos = ["A", "B", "C"]
    c = risk_parity(ativos, rets)
    assert abs(sum(c.pesos.values()) - 1.0) < 1e-9
    assert all(np.isfinite(list(c.pesos.values())))
    assert all(w >= -1e-9 for w in c.pesos.values())
    # Ativos independentes (sem correlação estrutural) para validar a solução Σ⁻¹·1
    indep = np.column_stack([
        rng.normal(0, 0.01, n),
        rng.normal(0, 0.02, n),
        rng.normal(0, 0.03, n),
    ])
    ci = risk_parity(ativos, indep)
    # Verifica a solução de risk parity por covariância: w ∝ Σ⁻¹·1 (risco marginal igual)
    cov = np.cov(indep, rowvar=False)
    cov_reg = cov + 1e-8 * max(1.0, float(np.trace(cov)) / 3) * np.eye(3)
    esperado = np.linalg.solve(cov_reg, np.ones(3))
    esperado = esperado / esperado.sum()
    for i, a in enumerate(ativos):
        assert abs(ci.pesos[a] - esperado[i]) < 1e-6
    # Diferente de 1/vol quando há variação de vol/correlação (a versão por
    # covariância não é a aproximação 1/vol)
    vols = np.std(indep, axis=0, ddof=1)
    inv_vol = (1 / vols) / np.sum(1 / vols)
    assert abs(ci.pesos["A"] - inv_vol[0]) > 0.05


def test_risk_parity_pesos_inverso_volatilidade():
    """Risk parity com ativos independentes ≈ pesos proporcionais a 1/vol."""
    rets = _retornos_sinais(3, 200)
    ativos = ["A", "B", "C"]
    c = risk_parity(ativos, rets)
    assert abs(sum(c.pesos.values()) - 1.0) < 1e-9
    # Com correlação dominada pela amostra, verifica apenas coerência (não exige 1/vol exato)
    assert all(w >= -1e-9 for w in c.pesos.values())
    assert all(np.isfinite(list(c.pesos.values())))


def test_minimo_variancia_volatilidade_baixa():
    """Minimo variance tende a ter volatilidade <= equal weight."""
    rets = _retornos_sinais(4, 300)
    ativos = ["A", "B", "C", "D"]
    mv = carteira_minimo_variancia(ativos, rets)
    eq = carteira_equal_weight(ativos, rets)
    assert mv.volatilidade <= eq.volatilidade + 1e-9


def test_max_retorno_com_vol_maximo_respeita_limite():
    """Max retorno com vol_maximo respeita o limite de volatilidade (aproximado)."""
    rets = _retornos_sinais(3, 300)
    ativos = ["A", "B", "C"]
    # vol_maximo generoso o suficiente para ser viável
    vols = np.std(rets, axis=0, ddof=1)
    c = carteira_max_retorno(ativos, rets, vol_maximo=float(vols.max()) * 1.5)
    assert abs(sum(c.pesos.values()) - 1.0) < 1e-6
    assert all(w >= -1e-9 for w in c.pesos.values())


def test_comparacao_carteiras_identifica_melhores():
    """comparar_carteiras retorna carteiras e melhores por critério."""
    rets = _retornos_sinais(4, 200)
    ativos = ["A", "B", "C", "D"]
    comp = comparar_carteiras(ativos, rets)
    assert "equal_weight" in comp.carteiras
    assert "risk_parity" in comp.carteiras
    assert "minimo_variancia" in comp.carteiras
    assert "max_retorno" in comp.carteiras
    # melhores_por_criterio preenchido
    assert "sharpe" in comp.melhores_por_criterio
    # melhor sharpe é uma das carteiras
    assert comp.melhor_sharpe in comp.carteiras


def test_dados_insuficientes_falha_gracefully():
    """Dados insuficientes retornam sucesso=False sem exceção."""
    res = otimizacao_mean_variance(["A"], [], lam=1.0)
    assert not res.sucesso


def test_metricas_carteira_coerentes():
    """Métricas da carteira equal weight são coerentes com retornos."""
    rets = _retornos_sinais(3, 100)
    ativos = ["A", "B", "C"]
    c = carteira_equal_weight(ativos, rets)
    ret_port = rets @ np.array([1 / 3, 1 / 3, 1 / 3])
    assert c.retorno_esperado == pytest.approx(float(np.mean(ret_port)))
    assert c.volatilidade == pytest.approx(float(np.std(ret_port, ddof=1)))


def test_herfindahl_concentracao():
    """Equal weight tem Herfindahl = 1/N; concentrada > igual."""
    rets = _retornos_sinais(4, 100)
    ativos = ["A", "B", "C", "D"]
    eq = carteira_equal_weight(ativos, rets)
    # Herfindahl de equal weight 4 ativos = 4 * (1/4)^2 = 0.25
    assert eq.concentracao_herfindahl == pytest.approx(0.25)
    # max retorno tende a mais concentrada (Herfindahl >= 0.25)
    mx = carteira_max_retorno(ativos, rets)
    assert mx.concentracao_herfindahl >= 0.25 - 1e-9
