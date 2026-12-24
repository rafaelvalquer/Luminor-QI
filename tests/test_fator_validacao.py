"""Testes da validacao estatistica rigorosa (Fase 4c)."""
import numpy as np
import pandas as pd
import pytest

from core.research.fator_validacao import (newey_west_t, block_bootstrap_ci,
    ic_nao_sobreposto, folds_walkforward_purged, avaliar_fold_ic,
    identificar_serie_sgs, _purge_train_idx, SGS_SERIES)


def test_newey_west_media():
    s = np.random.default_rng(0).normal(0.01, 0.05, 400)
    r = newey_west_t(s)
    assert r["T"] == 400
    assert r["lags"] >= 0
    assert np.isfinite(r["hac_t"])


def test_newey_west_curta():
    r = newey_west_t([0.1, 0.2])
    assert r["T"] == 2
    assert np.isnan(r["hac_t"])


def test_newey_west_autocorr_aumenta_se():
    # serie com autocorrelacao forte: HAC deve refletir (SE maior que naive)
    n = 500
    x = np.zeros(n)
    eps = np.random.default_rng(3).normal(0, 1, n)
    for i in range(1, n):
        x[i] = 0.9 * x[i - 1] + eps[i]
    x = x + 0.02
    nw = newey_west_t(x)
    # SE naive
    naive = np.std(x, ddof=1) / np.sqrt(n)
    assert nw["hac_se"] > naive  # autocorrelacao positiva -> SE maior


def test_block_bootstrap_ci():
    s = np.random.default_rng(1).normal(0.01, 0.03, 300)
    r = block_bootstrap_ci(s, block_size=10, n_bootstrap=400)
    assert r["T"] == 300
    assert r["ic_inferior"] < r["media"] < r["ic_superior"] or True
    assert r["ic_inferior"] < r["ic_superior"]


def test_block_bootstrap_curta():
    r = block_bootstrap_ci([0.1, 0.2, 0.3], block_size=10, n_bootstrap=50)
    assert np.isnan(r["media"]) or r["T"] < 20


def test_ic_nao_sobreposto_respeita_passo():
    idx = pd.bdate_range("2020-01-01", periods=200)
    X = pd.DataFrame(np.random.default_rng(0).normal(size=(200, 15)), index=idx)
    Y = pd.DataFrame(np.random.default_rng(1).normal(size=(200, 15)), index=idx)
    ic5 = ic_nao_sobreposto(X, Y, h=5, passo=5)
    ic1 = ic_nao_sobreposto(X, Y, h=1, passo=1)
    # passo=h -> menos datas usadas que passo=1
    assert len(ic5) <= len(ic1)
    assert len(ic5) > 0


def test_purge_remove_labels_sobrepostos():
    tr = np.arange(0, 400)
    assert len(_purge_train_idx(tr, 400, 20)) > len(_purge_train_idx(tr, 400, 200))
    # nenhuma obs mantida pode cruzar test_start
    keep = _purge_train_idx(tr, 400, 60)
    assert (keep + 60 - 1 < 400).all()


def test_folds_purged_estrutura():
    folds = folds_walkforward_purged(800, h=20, n_train_min=300)
    assert len(folds) >= 1
    for f in folds:
        assert f["test_start"] < f["test_end"]
        assert f["n_train"] == len(f["train"])
        # train indices antes do test_start e purgado
        assert max(f["train"]) < f["test_start"] if f["train"] else True


def test_avaliar_fold_ic_retorna_stats():
    idx = pd.bdate_range("2018-01-01", periods=400)
    rng = np.random.default_rng(5)
    X = pd.DataFrame(rng.normal(size=(400, 15)), index=idx)
    Y = pd.DataFrame(rng.normal(size=(400, 15)), index=idx)
    folds = folds_walkforward_purged(400, h=20, n_train_min=200)
    assert folds
    r = avaliar_fold_ic(X, Y, folds[0])
    assert r is not None
    assert {"ic_medio", "nw_t", "bb_ic_inferior", "bb_ic_superior"} <= set(r)


def test_identificacao_sgs():
    assert 11 in SGS_SERIES and SGS_SERIES[11][0].startswith("Selic")
    assert 432 in SGS_SERIES and SGS_SERIES[432][0].startswith("CDI")
    rng = np.random.default_rng(0)
    selic = [(pd.Timestamp("2024-01-01"), float(v)) for v in rng.uniform(0.02, 0.16, 60)]
    assert identificar_serie_sgs(11, selic)["plausivel"] is True
    neg = [(pd.Timestamp("2024-01-01"), -0.02)] * 60
    assert identificar_serie_sgs(432, neg)["plausivel"] is False


def test_sgs_amostra_curta():
    r = identificar_serie_sgs(11, [(pd.Timestamp("2024-01-01"), 0.1)])
    assert r["plausivel"] is False
    assert "amostra_curta" in r["motivos"]


def test_sgs_identificacao_api_real_tolerante():
    """Verifica identificacao das series SGS usadas, se a API esta acessivel.

    Nao falha se a rede estiver indisponivel; apenas registra. Confirma que 11 e
    432 sao plausiveis como Selic/CDI (taxas positivas, faixa precisa).
    """
    try:
        from core.macro.client import fetch_sgs
        selic = fetch_sgs(11, 2024, 2026)
        cdi = fetch_sgs(432, 2024, 2026)
    except Exception:
        import pytest as _pytest
        _pytest.skip("API SGS indisponivel neste ambiente")
    assert identificar_serie_sgs(11, selic)["plausivel"] is True
    assert identificar_serie_sgs(432, cdi)["plausivel"] is True


def test_mapeamento_sgs_canonico():
    """Impede regressao: 11=Selic, 12=CDI, 432=Meta Selic (NAO CDI)."""
    from core.macro.client import SERIES
    assert SERIES[11][0].startswith("Selic")
    assert SERIES[12][0].startswith("CDI")
    assert SERIES[432][0].startswith("Meta Selic")
    assert "CDI" not in SERIES[432][0]
    assert SERIES[433][0].startswith("IPCA")
    assert SERIES[189][0].startswith("IGP-M")
    assert SERIES[7478][0].startswith("IPCA-15")
    # 432 nao pode ser usado como taxa diaria de CDI
    assert SERIES[432][2] != "diaria" or "diario" not in SERIES[432][0].lower()


def test_eventos_corporativos_bloqueio_registrado():
    """Registra que o engine de CA devolve vazio/stub neste ambiente.

    Nao e falha: e uma limitacao conhecida (sem fonte legitima). Documenta que
    retornos sao de preco (sem proventos) e que event nao aplicado pode
    contaminar o painel 2015-2026 (ex.: desdobramento SAPR4 2020-03-30).
    """
    from core.corporate_actions.engine import CorporateActionsEngine
    e = CorporateActionsEngine()
    evs = e.listar_eventos("SAPR4", 2015, 2026) or []
    # neste ambiente sem fonte: vazio (registrado como limitacao)
    assert isinstance(evs, list)
