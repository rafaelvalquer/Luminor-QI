"""Testes do benchmark CDI e metricas (ETAPA 2.5/4)."""
import math

import numpy as np
import pandas as pd
import pytest

from core.benchmark.cdi import (fator_diario, curva_cdi, curva_cdi_multi_cenarios,
                            CENARIOS_PADRAO, CenarioCDI)
from core.benchmark.metrics import (retorno_acumulado, cagr, sharpe, sortino,
    max_drawdown, alfa_beta, tracking_error, information_ratio, expected_shortfall,
    omega, ulcer_index, medir_tudo)


def test_fator_diario_unit():
    # 10% a.a. com 252 dias -> fator > 1 e < 1.10 (nao e 0.10 diario)
    f = fator_diario(0.10, 252)
    assert 1.0 < f < 1.10
    assert abs(f ** 252 - 1.10) < 1e-9  # composicao recupera a taxa anual
    # erro comum: usar 0.10 direto como fator diario daria 1.10/dia (absurdo)
    assert f < 1.01


def test_fator_diario_erro():
    with pytest.raises(ValueError):
        fator_diario(0.0, 0)
    with pytest.raises(ValueError):
        fator_diario(-1.5, 252)


def test_curva_cdi_constante_composicao():
    # taxa constante 10% a.a. -> capital composto ~ (1.10)^(anos)
    idx = pd.bdate_range("2020-01-01", periods=252 * 2)
    taxas = pd.Series(0.10, index=idx)
    cap = curva_cdi(taxas, CENARIOS_PADRAO["cdi_bruto_100"], capital_inicial=1.0, dias_ano=252)
    # 2 anos (504 dias) -> ~1.10^2 = 1.21
    assert cap.iloc[-1] == pytest.approx(1.10 ** 2, rel=1e-6)
    # monotonicamente crescente
    assert (cap.diff().dropna() > 0).all()


def test_curva_cdi_cenarios_ordenados():
    idx = pd.bdate_range("2021-01-01", periods=252 * 3)
    taxas = pd.Series(0.12, index=idx)
    df = curva_cdi_multi_cenarios(taxas, dias_ano=252)
    assert {"cdi_90", "cdi_100", "cdi_105", "cdi_110"} <= set(df.columns)
    # 110% > 105% > 100% > 90% no patrimonio final
    assert df["cdi_110"].iloc[-1] > df["cdi_105"].iloc[-1] > df["cdi_100"].iloc[-1] > df["cdi_90"].iloc[-1]


def test_curva_cdi_imposto_reduz():
    idx = pd.bdate_range("2021-01-01", periods=252 * 2)
    taxas = pd.Series(0.15, index=idx)
    bruto = curva_cdi(taxas, CENARIOS_PADRAO["cdi_bruto_100"], dias_ano=252)
    liquido = curva_cdi(taxas, CENARIOS_PADRAO["cdi_liquidado_100"], dias_ano=252)
    assert liquido.iloc[-1] < bruto.iloc[-1]


def test_metricas_acumulado_cagr():
    r = [0.01] * 252  # 252 dias a 1% ao dia -> 1 ano
    total = retorno_acumulado(r)
    assert total == pytest.approx(1.01 ** 252 - 1)
    # com exatamente 1 ano, CAGR = retorno acumulado
    assert cagr(r, 252) == pytest.approx(total, rel=1e-9)


def test_metricas_drawdown():
    eq = [100, 120, 60, 90, 130]
    assert max_drawdown(eq) == pytest.approx(60 / 120 - 1)  # -50% no pico 120
    assert ulcer_index(eq) > 0


def test_alfa_beta_simples():
    rng = np.random.default_rng(0)
    m = rng.normal(0.0005, 0.01, 500)
    # estratategia = 1.2*m + alfa constante (diario)
    r = 1.2 * m + 0.0002
    ab = alfa_beta(r, m, rf=0.0)
    assert ab["beta"] == pytest.approx(1.2, abs=0.05)
    assert ab["alfa"] == pytest.approx(0.0002, abs=0.001)
    assert ab["r2"] > 0.9
    # alfa anualizado = alfa*252
    assert ab["alfa_anualizado"] == pytest.approx(ab["alfa"] * 252, rel=1e-6)


def test_tracking_error_ir():
    rng = np.random.default_rng(1)
    r = rng.normal(0.001, 0.01, 300)
    b = rng.normal(0.0008, 0.01, 300)
    te = tracking_error(r, b)
    ir = information_ratio(r, b)
    assert te > 0
    assert np.isfinite(ir)


def test_expected_shortfall_omega():
    r = np.array([-0.05, -0.02, 0.01, 0.03, 0.04, 0.05])
    es = expected_shortfall(r, 0.95)
    assert es >= 0.02  # perda esperada no cauda
    # positivas: .01+.03+.04+.05 = .13 ; negativas: .05+.02 = .07
    assert omega(r) == pytest.approx(0.13 / 0.07)


def test_medir_tudo_completo():
    rng = np.random.default_rng(2)
    r = rng.normal(0.001, 0.012, 500)
    b = rng.normal(0.0008, 0.012, 500)
    m = rng.normal(0.001, 0.015, 500)
    out = medir_tudo(r, benchmark=b, mercados=m, rf=0.0)
    for k in ["retorno_acumulado", "cagr", "volatilidade", "sharpe", "sortino",
              "max_drawdown", "alfa", "beta", "tracking_error", "information_ratio",
              "expected_shortfall_95", "omega"]:
        assert k in out
    assert out["beta"] is not None and np.isfinite(out["beta"])
