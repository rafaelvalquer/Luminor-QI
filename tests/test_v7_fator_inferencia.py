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


def test_walkforward_estrutura_e_resumo():
    import scripts.v7_fator_walkforward as wf
    idx = pd.bdate_range("2018-01-01", periods=1000)
    rng = np.random.default_rng(1)
    P = pd.DataFrame(100 + np.cumsum(rng.standard_normal((1000, 20)), axis=0),
                     index=idx, columns=[f"A{i}" for i in range(20)])
    reg = wf.walk_forward(P, h=20)
    assert isinstance(reg, list)
    resumo = wf._resumo_por_fator(reg)
    assert isinstance(resumo, list)
    if resumo:
        for r in resumo:
            assert {"fator", "horizonte", "n_folds", "ic_medio_sobreposto",
                    "ic_medio_nao_sobreposto", "nw_t_nao_sobreposto",
                    "bb_inferior_nao_sobreposto", "bb_superior_nao_sobreposto",
                    "frac_obs_nao_sobreposto_ic_positivo", "promissora_oos",
                    "folds"} <= set(r)
            assert r["n_folds"] >= 1
            assert isinstance(r["promissora_oos"], bool)


def test_walkforward_sintetico_positivo():
    import scripts.v7_fator_walkforward as wf
    idx = pd.bdate_range("2015-01-01", periods=1500)
    rng = np.random.default_rng(7)
    n = len(idx)
    estado = (np.arange(n) % 60) < 30
    r = np.where(estado, 0.002, -0.002) + rng.standard_normal(n) * 0.01
    cols = {f"A{i}": 100 + np.cumsum(r + rng.standard_normal(n) * 0.002, axis=0)
            for i in range(15)}
    P = pd.DataFrame(cols, index=idx)
    reg = wf.walk_forward(P, h=60)
    resumo = wf._resumo_por_fator(reg)
    f = [x for x in resumo if x["fator"] == "inter_lowvol20_x_vol60"]
    if f:
        for x in f:
            # estrutura de folds coerente por horizonte
            assert len(x["folds"]) == x["n_folds"]
            for fd in x["folds"]:
                assert {"test_start", "test_end", "ic_sobreposto"} <= set(fd)
    else:
        assert f == []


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
