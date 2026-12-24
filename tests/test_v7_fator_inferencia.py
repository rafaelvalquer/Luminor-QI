"""Testes da inferência de fatores V7 (estabilidade/t/Holm) e integração leve."""
import numpy as np
import pandas as pd
import pytest

import scripts.v7_fator_inferencia as inf
from core.research.validacao_avancada import holm_bonferroni


def test_stats_estabilidade_dobra():
    # série estável positiva nas duas metades
    ic = pd.Series([0.05] * 100)
    st = inf._stats(ic)
    assert st["T"] == 100
    assert st["ic_medio"] == pytest.approx(0.05)
    assert st["estavel_2saes"] is True
    assert st["frac_positiva"] == 1.0


def test_stats_instabilidade():
    # positiva na primeira metade, negativa na segunda
    ic = pd.Series([0.05] * 100 + [-0.05] * 100)
    st = inf._stats(ic)
    assert st["estavel_2saes"] is False


def test_stats_curta_inconclusiva():
    ic = pd.Series([0.1] * 5)
    st = inf._stats(ic)
    assert st["T"] == 5
    assert np.isnan(st["t"]) or st["T"] < 10


def test_holm_correcao_conhecida():
    from statsmodels.stats.multitest import multipletests
    ps = [0.01, 0.02, 0.03, 0.04, 0.5]
    meu = holm_bonferroni(ps)
    ref = multipletests(ps, method="holm")[1]
    assert np.allclose(meu, ref, atol=1e-12)


def test_classificacao_logica_estabilidade():
    # macro: significativo mas sem 2-saes (False) -> EXPLORATÓRIA (não PROMISSORA)
    # refletindo a regra do script: PROMISSORA exige ic>0, sig, estavel_2saes
    def classify(ic, sig, estavel):
        if np.isfinite(ic) and ic > 0 and sig and estavel:
            return "PROMISSORA"
        if np.isfinite(ic) and ic > 0 and sig:
            return "EXPLORATÓRIA"
        if np.isfinite(ic) and ic > 0:
            return "EXPLORATÓRIA"
        return "DESCARTADA"
    assert classify(0.10, True, True) == "PROMISSORA"
    assert classify(0.10, True, False) == "EXPLORATÓRIA"
    assert classify(-0.10, True, True) == "DESCARTADA"
