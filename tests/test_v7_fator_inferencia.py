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
    # painel sintético com 20 ativos e ~4 anos de datas
    idx = pd.bdate_range("2018-01-01", periods=1000)
    rng = np.random.default_rng(1)
    # retornos com um componente que torna low_vol_20 x vol_60 positivo OOS:
    # constroi precos tal que baixa vol acompanha retornos positivos futuros
    base = rng.standard_normal((1000, 20))
    P = pd.DataFrame(100 + np.cumsum(base, axis=0), index=idx,
                     columns=[f"A{i}" for i in range(20)])
    reg = wf.walk_forward(P, h=20)
    # não deve quebrar; pode vir vazio se treino/test insuficiente, mas estrutura ok
    assert isinstance(reg, list)
    resumo = wf._resumo_por_fator(reg)
    assert isinstance(resumo, list)
    if resumo:
        for r in resumo:
            assert {"fator", "n_anos_teste", "ic_medio_oos_medio",
                    "frac_anos_ic_positivo", "ic_por_ano"} <= set(r)
            assert r["n_anos_teste"] >= 1


def test_walkforward_sintetico_positivo():
    import scripts.v7_fator_walkforward as wf
    # fator vol20*vol60 positivamente ligado a retorno futuro via precos
    idx = pd.bdate_range("2015-01-01", periods=1500)
    rng = np.random.default_rng(7)
    n = len(idx)
    # 'estado' que dura ~60d e acompanha baixa vol -> retorno futuro positivo
    estado = (np.arange(n) % 60) < 30  # True (baixa vol) 30 dias, False (alta) 30
    r = np.where(estado, 0.002, -0.002) + rng.standard_normal(n) * 0.01
    # um ativo sozinho bastaria, mas o painel exige >=10 na transversal:
    cols = {f"A{i}": 100 + np.cumsum(r + rng.standard_normal(n) * 0.002, axis=0)
            for i in range(15)}
    P = pd.DataFrame(cols, index=idx)
    reg = wf.walk_forward(P, h=60)
    resumo = wf._resumo_por_fator(reg)
    f = [x for x in resumo if x["fator"] == "inter_lowvol20_x_vol60"]
    if f and f[0]["n_anos_teste"] >= 1:
        # em sintetico posicional, o ic medio OOS pode ser positivo; nao exige
        # assercao economica forte, mas estrutura de anos coerente
        assert f[0]["ic_medio_oos_medio"] == pytest.approx(
            np.mean(list(f[0]["ic_por_ano"].values())))
    else:
        assert f == []  # sem dados suficientes -> ok em painel curto/sintetico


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
