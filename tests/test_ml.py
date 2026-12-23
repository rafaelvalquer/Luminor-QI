"""Testes para core/research/ml.py (V6 — Fase 5)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.ml import (
    calibracao_probabilistica,
    calcular_expectativa_financeira,
    clustering_kmeans,
    criar_modelo_supervisionado,
    detectar_anomalias,
    treinar_e_avaliar_temporal,
)


def test_criar_modelo_ridge():
    m = criar_modelo_supervisionado("ridge", "regressao")
    assert m is not None
    assert hasattr(m, "fit")


def test_criar_modelo_rf_classificacao():
    m = criar_modelo_supervisionado("rf", "classificacao")
    assert m is not None
    assert hasattr(m, "predict_proba")


def test_treinar_e_avaliar_temporal_regressao():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(200, 5))
    y = X[:, 0] * 2 + rng.normal(0, 0.1, size=200)
    modelo = criar_modelo_supervisionado("ridge", "regressao")
    res = treinar_e_avaliar_temporal(X, y, modelo, n_splits=3)
    assert "folds" in res
    assert res["n_folds"] == 3
    assert res["mse_medio"] is not None
    assert res["r2_medio"] is not None


def test_treinar_e_avaliar_temporal_classificacao():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(200, 5))
    y = (X[:, 0] > 0).astype(float)
    modelo = criar_modelo_supervisionado("rf", "classificacao")
    res = treinar_e_avaliar_temporal(X, y, modelo, n_splits=3)
    assert "folds" in res
    assert res["n_folds"] == 3


def test_treinar_insuficiente():
    X = np.array([[1.0, 2.0]])
    y = np.array([1.0])
    modelo = criar_modelo_supervisionado("ridge", "regressao")
    res = treinar_e_avaliar_temporal(X, y, modelo, n_splits=3)
    assert "erro" in res


def test_detectar_anomalias():
    rng = np.random.default_rng(42)
    X = rng.normal(0, 1, size=(100, 3))
    # Adicionar outliers
    X[0] = [10, 10, 10]
    X[1] = [-10, -10, -10]
    labels = detectar_anomalias(X, contaminacao=0.05)
    assert len(labels) == 100
    assert -1 in labels  # pelo menos uma anomalia


def test_clustering_kmeans():
    rng = np.random.default_rng(42)
    X = np.vstack([rng.normal(0, 0.5, size=(50, 2)), rng.normal(5, 0.5, size=(50, 2))])
    res = clustering_kmeans(X, n_clusters=2)
    assert "labels" in res
    assert "centros" in res
    assert len(res["labels"]) == 100
    assert res["n_clusters"] == 2


def test_calcular_expectativa_financeira():
    exp = calcular_expectativa_financeira(
        prob_ganho=0.6, ganho_medio=0.05,
        prob_perda=0.4, perda_media=0.03,
        custos=0.001,
    )
    assert isinstance(exp, float)
    # 0.6*0.05 - 0.4*0.03 - 0.001 = 0.03 - 0.012 - 0.001 = 0.017
    assert abs(exp - 0.017) < 1e-10


def test_calibracao_probabilistica():
    y = np.array([0, 0, 1, 1, 1, 0, 1, 0])
    p = np.array([0.1, 0.2, 0.8, 0.9, 0.7, 0.3, 0.85, 0.15])
    res = calibracao_probabilistica(y, p)
    assert "brier_score" in res
    assert "ece" in res
    assert "bins" in res
    assert 0 <= res["brier_score"] <= 1


def test_ml_dados_reais_itub4():
    from core.research.dados import carregar_candles
    from core.research.estatistica import retornos_log

    candles = carregar_candles("ITUB4", 2019, 2022)
    precos = np.array([c.fechamento for c in candles], dtype=float)
    retornos = retornos_log(precos)

    # Criar features simples (lagged returns)
    n = len(retornos)
    X = np.column_stack([retornos[i - 5:i] for i in range(5, n)])
    X = X.T  # (n-5, 5)
    y = retornos[5:]  # forward return 1 dia

    modelo = criar_modelo_supervisionado("ridge", "regressao")
    res = treinar_e_avaliar_temporal(X, y, modelo, n_splits=3)
    assert res["n_folds"] == 3
    assert res["r2_medio"] is not None
