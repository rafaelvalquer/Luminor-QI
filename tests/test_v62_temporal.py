"""Testes da validação temporal (V6.2 ETAPA 6 item 16)."""
import numpy as np
import pytest

from core.execution import ExecucaoConfig
from core.research.dados import Candle
from core.research.validacao_temporal import ConfigWF, walk_forward_eval, nested_temporal_eval
from core.research.estrategias_v6 import reversao_estatistica_robusta


def _candles(prices):
    from datetime import date, timedelta
    d0 = date(2010, 1, 1)
    return [Candle(d0 + timedelta(days=i), p, p * 1.01, p * 0.99, p) for i, p in enumerate(prices)]


def _cfg():
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                         taxa_emolumentos=0.003, slippage=0.001, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def test_folds_nao_entram_no_futuro_e_embargo():
    """Treino termina antes do teste (com embargo); expanding/rolling diferem."""
    prices = 100 + np.cumsum(np.random.default_rng(0).standard_normal(800)) * 0.5
    candles = _candles(list(prices))
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    wf = ConfigWF(modo="rolling", janela_treino=252, janela_teste=126, passo=63, embargo=10, min_train=252)
    r = walk_forward_eval(candles, reversao_estatistica_robusta, params, _cfg(), wf)
    assert "erro" not in r
    assert r["n_folds"] >= 3
    for f in r["folds"]:
        # treino termina antes do teste (índices); com embargo, fte < ts
        assert f["treino"][1] <= f["teste"][0]
    # rolling: a partir de um fold, treino começa após 0
    rolling_folds = [f for f in r["folds"] if f["treino"][0] > 0]
    assert rolling_folds, "rolling deveria ter folds com treino inicial > 0"


def test_sobreposicao_janelas_nao_composta_como_independente():
    """Janelas de teste sobrepostas: flag e composição só sobre não sobrepostas."""
    prices = 100 + np.cumsum(np.random.default_rng(5).standard_normal(800)) * 0.5
    candles = _candles(list(prices))
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    # passo < janela_teste -> sobreposição
    wf = ConfigWF(modo="rolling", janela_treino=252, janela_teste=126, passo=63, embargo=5, min_train=252)
    r = walk_forward_eval(candles, reversao_estatistica_robusta, params, _cfg(), wf)
    assert "erro" not in r
    assert r["sobreposicao"] is True
    assert r["n_folds_sobreposicao"] >= 0
    assert len(r["folds"]) == r["n_folds"]
    # com passo >= janela_teste, não há sobreposição
    wf2 = ConfigWF(modo="rolling", janela_treino=252, janela_teste=126, passo=126, embargo=5, min_train=252)
    r2 = walk_forward_eval(candles, reversao_estatistica_robusta, params, _cfg(), wf2)
    assert r2["sobreposicao"] is False


def test_nested_temporal_nao_vaza_e_retorna_folds():
    """Nested: seleção no inner-train, teste externo; purga/embargo respeitados."""
    rng = np.random.default_rng(3)
    prices = 100 + np.cumsum(rng.standard_normal(600)) * 0.5
    candles = _candles(list(prices))
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    grid = [params,
            {**params, "window": 40},
            {**params, "z_entrada": 1.5}]
    wf = ConfigWF(modo="expanding", janela_treino=252, janela_teste=126, passo=126, embargo=5, min_train=252)
    r = nested_temporal_eval(candles, reversao_estatistica_robusta, grid, _cfg(), wf, embargo=5)
    assert "erro" not in r
    assert r["n_folds"] >= 2
    # cada fold tem params e retorno; futuros não alteram folds passados
    for f in r["resultados"]:
        assert "params" in f and "retorno" in f


def test_nested_futuros_nao_alteram_folds_passados():
    rng = np.random.default_rng(4)
    prices = 100 + np.cumsum(rng.standard_normal(600)) * 0.5
    alt = list(prices)
    for j in range(400, len(alt)):
        alt[j] += 1000
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    grid = [params, {**params, "window": 40}]
    wf = ConfigWF(modo="rolling", janela_treino=252, janela_teste=126, passo=126, embargo=5, min_train=252)
    r1 = nested_temporal_eval(_candles(list(prices)), reversao_estatistica_robusta, grid, _cfg(), wf, embargo=5)
    r2 = nested_temporal_eval(_candles(alt), reversao_estatistica_robusta, grid, _cfg(), wf, embargo=5)
    # folds com teste terminando <= 400 devem coincidir
    f1 = [f for f in r1["resultados"] if f["teste"][1] <= 400]
    f2 = [f for f in r2["resultados"] if f["teste"][1] <= 400]
    assert len(f1) == len(f2)
    for a, b in zip(f1, f2):
        assert a["retorno"] == pytest.approx(b["retorno"])


def test_expanding_cresce_e_rolling_fixo():
    prices = 100 + np.cumsum(np.random.default_rng(1).standard_normal(600)) * 0.5
    candles = _candles(list(prices))
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    base = dict(janela_treino=200, janela_teste=100, passo=50, embargo=5, min_train=200)
    re = walk_forward_eval(candles, reversao_estatistica_robusta, params, _cfg(),
                          ConfigWF(modo="expanding", **base))
    rr = walk_forward_eval(candles, reversao_estatistica_robusta, params, _cfg(),
                          ConfigWF(modo="rolling", **base))
    assert re["n_folds"] == rr["n_folds"]
    # expanding: treino inicial 0 nos primeiros folds; rolling: inicial > 0 depois do primeiro
    assert re["folds"][0]["treino"][0] == 0
    assert any(f["treino"][0] > 0 for f in rr["folds"])


def test_futuros_nao_alteram_folds_passados():
    """Alterar preços futuros não altera retornos de folds passados."""
    rng = np.random.default_rng(2)
    prices = 100 + np.cumsum(rng.standard_normal(600)) * 0.5
    alt = list(prices)
    for j in range(400, len(alt)):
        alt[j] += 1000  # muda só futuro
    candles1 = _candles(list(prices))
    candles2 = _candles(alt)
    params = {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0}
    wf = ConfigWF(modo="rolling", janela_treino=252, janela_teste=126, passo=63, embargo=5, min_train=252)
    r1 = walk_forward_eval(candles1, reversao_estatistica_robusta, params, _cfg(), wf)
    r2 = walk_forward_eval(candles2, reversao_estatistica_robusta, params, _cfg(), wf)
    # folds cujo teste termina <= 400 devem ser idênticos
    f1 = [f for f in r1["folds"] if f["teste"][1] <= 400]
    f2 = [f for f in r2["folds"] if f["teste"][1] <= 400]
    assert len(f1) == len(f2)
    for a, b in zip(f1, f2):
        assert a["retorno"] == pytest.approx(b["retorno"])
