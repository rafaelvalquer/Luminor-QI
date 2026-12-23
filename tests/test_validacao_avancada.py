"""Testes para core/research/validacao_avancada.py (V6 — Fase 9)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.validacao_avancada import (
    block_bootstrap,
    hansen_spa,
    nested_temporal_validation,
    purged_cv_indices,
    stationary_bootstrap,
    walk_forward_expanding,
    walk_forward_rolling,
    white_reality_check,
)


def test_purged_cv_indices():
    splits = purged_cv_indices(n=100, n_splits=5, purge=5, embargo=2)
    assert len(splits) > 0
    for train_idx, test_idx in splits:
        assert len(train_idx) > 0
        assert len(test_idx) > 0
        # Sem sobreposição
        assert len(set(train_idx) & set(test_idx)) == 0


def test_purged_cv_purge_embargo():
    splits = purged_cv_indices(n=100, n_splits=3, purge=10, embargo=5)
    # Verificar que purge e embargo são aplicados
    for train_idx, test_idx in splits:
        # Train não deve conter índices próximos ao teste
        test_min = min(test_idx)
        test_max = max(test_idx)
        # Purge: não deve ter índices entre test_min-10 e test_min
        for idx in train_idx:
            assert not (test_min - 10 <= idx < test_min)
            # Embargo: não deve ter índices entre test_max e test_max+5
            assert not (test_max < idx <= test_max + 5)


def test_block_bootstrap_shape():
    serie = np.random.default_rng(42).normal(0, 1, size=100)
    boot = block_bootstrap(serie, block_size=10, n_bootstrap=50)
    assert boot.shape == (50, 100)


def test_block_bootstrap_preserva_media():
    serie = np.random.default_rng(42).normal(5, 2, size=200)
    boot = block_bootstrap(serie, block_size=10, n_bootstrap=100)
    medias = np.mean(boot, axis=1)
    # Média do bootstrap deve estar próxima da original
    assert abs(np.mean(medias) - np.mean(serie)) < 0.5


def test_stationary_bootstrap_shape():
    serie = np.random.default_rng(42).normal(0, 1, size=100)
    boot = stationary_bootstrap(serie, expected_block=10.0, n_bootstrap=50)
    assert boot.shape == (50, 100)


def test_white_reality_check_superior():
    rng = np.random.default_rng(42)
    strat = rng.normal(0.01, 0.02, size=200)  # estratégia com retorno positivo
    bench = rng.normal(0.001, 0.02, size=200)  # benchmark com retorno menor
    res = white_reality_check(strat, bench, n_bootstrap=200)
    assert "t_stat" in res
    assert "p_valor" in res
    assert "superior" in res
    assert 0 <= res["p_valor"] <= 1


def test_white_reality_check_nao_superior():
    rng = np.random.default_rng(42)
    strat = rng.normal(0.001, 0.02, size=200)
    bench = rng.normal(0.01, 0.02, size=200)  # benchmark melhor
    res = white_reality_check(strat, bench, n_bootstrap=200)
    assert res["superior"] is False or res["p_valor"] > 0.01


def test_hansen_spa():
    rng = np.random.default_rng(42)
    strat = rng.normal(0.01, 0.02, size=200)
    bench = rng.normal(0.001, 0.02, size=200)
    res = hansen_spa(strat, bench, n_bootstrap=200)
    assert "spa_stat" in res
    assert "p_valor" in res
    assert "superior" in res


def test_walk_forward_expanding():
    dados = np.arange(200)
    res = walk_forward_expanding(dados, None, None, janela_minima=50)
    assert res["n_janelas"] > 0
    assert all(m["treino_size"] >= 50 for m in res["metricas"])


def test_walk_forward_rolling():
    dados = np.arange(200)
    res = walk_forward_rolling(dados, None, None, janela_treino=50, janela_teste=20)
    assert res["n_janelas"] > 0
    assert all(m["treino_size"] == 50 for m in res["metricas"])
    assert all(m["teste_size"] == 20 for m in res["metricas"])


def test_nested_temporal_validation():
    splits = nested_temporal_validation(n=200, outer_splits=3, inner_splits=2)
    assert len(splits) == 3
    for s in splits:
        assert "outer_train" in s
        assert "outer_test" in s
        assert "inner_splits" in s
        assert s["inner_splits"] >= 0


def test_validacao_dados_reais_itub4():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2022)
    precos = np.array([c.fechamento for c in candles], dtype=float)
    retornos = np.diff(np.log(precos))

    # White Reality Check: estratégia vs Buy & Hold
    bench = np.zeros(len(retornos))  # benchmark = 0
    res = white_reality_check(retornos, bench, n_bootstrap=100)
    assert res["p_valor"] is not None

    # Block bootstrap
    boot = block_bootstrap(retornos, block_size=10, n_bootstrap=50)
    assert boot.shape == (50, len(retornos))

    # Purged CV
    splits = purged_cv_indices(len(retornos), n_splits=5, purge=5, embargo=2)
    assert len(splits) > 0
