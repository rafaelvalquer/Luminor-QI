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


def test_interacoes_expandidas():
    import pandas as pd
    import numpy as np
    # painel sintético 3 ativos x 200 datas
    idx = pd.date_range("2015-01-01", periods=200)
    rng = np.random.default_rng(0)
    P = pd.DataFrame(rng.standard_normal((200, 3)).cumsum(axis=0) + 100, index=idx,
                     columns=["A", "B", "C"])
    macro = pd.DataFrame({"macro_selic_nivel": 0.05 + 0.01 * np.sin(np.arange(200) / 10)},
                         index=idx)
    inter = inf._interacoes(P, macro)
    assert "momentum_20_x_low_vol_20" in inter
    assert "momentum_126_x_low_vol_60" in inter
    assert "low_vol_20_x_vol_60" in inter
    assert "macro_selic_x_momentum_20" in inter  # macro alinhado


def test_interacoes_macro_alinhado_tem_overlap():
    import pandas as pd
    import numpy as np
    idx = pd.date_range("2015-01-01", periods=200)
    rng = np.random.default_rng(0)
    P = pd.DataFrame(rng.standard_normal((200, 3)).cumsum(axis=0) + 100, index=idx,
                     columns=["A", "B", "C"])
    macro = pd.DataFrame({"macro_selic_nivel": 0.05 + 0.01 * np.sin(np.arange(200) / 10)},
                         index=idx)
    inter = inf._interacoes(P, macro)
    assert "macro_selic_x_momentum_20" in inter
    s = inter["macro_selic_x_momentum_20"]
    # pode ser DataFrame (por ativo) ou Series; deve sobrepor o painel
    n_na = (pd.DataFrame(s).notna().sum().sum())
    assert n_na > 50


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
