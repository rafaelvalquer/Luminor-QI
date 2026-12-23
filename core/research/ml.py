"""Módulo de aprendizado de máquina para pesquisa quantitativa V6 (Fase 5).

Implementa modelos supervisionados e não supervisionados usando scikit-learn,
com foco em:
- Calibração probabilística (Brier score, log loss)
- Validação temporal (purged CV, embargo)
- Feature engineering causal
- Expectativa financeira líquida

Referências:
- López de Prado (2018): Advances in Financial Machine Learning
- Hastie, Tibshirani & Friedman (2009): Elements of Statistical Learning
- Pedregosa et al. (2011): Scikit-learn
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    IsolationForest,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import (
    ElasticNet,
    Lasso,
    LinearRegression,
    LogisticRegression,
    Ridge,
)
from sklearn.metrics import (
    brier_score_loss,
    log_loss,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import TimeSeriesSplit
from sklearn.preprocessing import StandardScaler


def criar_modelo_supervisionado(
    tipo: str = "ridge",
    tarefa: str = "regressao",
    **kwargs: Any,
) -> Any:
    """Cria modelo supervisionado conforme tipo e tarefa.

    Tipos: ridge, lasso, elasticnet, linear, rf, gb
    Tarefa: regressao ou classificacao
    """
    if tarefa == "regressao":
        if tipo == "ridge":
            return Ridge(alpha=kwargs.get("alpha", 1.0))
        elif tipo == "lasso":
            return Lasso(alpha=kwargs.get("alpha", 1.0), max_iter=5000)
        elif tipo == "elasticnet":
            return ElasticNet(alpha=kwargs.get("alpha", 1.0), l1_ratio=kwargs.get("l1_ratio", 0.5), max_iter=5000)
        elif tipo == "linear":
            return LinearRegression()
        elif tipo == "rf":
            return RandomForestRegressor(n_estimators=kwargs.get("n_estimators", 100), random_state=42, n_jobs=-1)
        elif tipo == "gb":
            return GradientBoostingRegressor(n_estimators=kwargs.get("n_estimators", 100), random_state=42)
        else:
            raise ValueError(f"Tipo desconhecido: {tipo}")
    else:  # classificacao
        if tipo == "logistic":
            return LogisticRegression(max_iter=1000, random_state=42)
        elif tipo == "rf":
            return RandomForestClassifier(n_estimators=kwargs.get("n_estimators", 100), random_state=42, n_jobs=-1)
        elif tipo == "gb":
            return GradientBoostingClassifier(n_estimators=kwargs.get("n_estimators", 100), random_state=42)
        else:
            raise ValueError(f"Tipo desconhecido para classificacao: {tipo}")


def treinar_e_avaliar_temporal(
    X: np.ndarray,
    y: np.ndarray,
    modelo: Any,
    n_splits: int = 5,
    scaler: bool = True,
) -> dict[str, Any]:
    """Treina e avalia modelo com TimeSeriesSplit (purged CV simplificado).

    Retorna métricas por fold e agregadas.
    """
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    if X.ndim != 2 or len(X) != len(y) or len(X) < n_splits + 2:
        return {"erro": "dados_insuficientes"}

    tscv = TimeSeriesSplit(n_splits=n_splits)
    resultados_folds = []

    for fold, (train_idx, test_idx) in enumerate(tscv.split(X)):
        X_train, X_test = X[train_idx], X[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        if scaler:
            sc = StandardScaler()
            X_train = sc.fit_transform(X_train)
            X_test = sc.transform(X_test)

        try:
            modelo_fold = modelo.__class__(**modelo.get_params())
        except Exception:
            modelo_fold = modelo

        try:
            modelo_fold.fit(X_train, y_train)
            y_pred = modelo_fold.predict(X_test)

            if hasattr(modelo_fold, "predict_proba"):
                y_proba = modelo_fold.predict_proba(X_test)
                if y_proba.shape[1] == 2:
                    proba_pos = y_proba[:, 1]
                else:
                    proba_pos = None
            else:
                proba_pos = None

            metricas = {
                "fold": fold,
                "n_train": len(train_idx),
                "n_test": len(test_idx),
                "mse": float(mean_squared_error(y_test, y_pred)),
                "r2": float(r2_score(y_test, y_pred)),
            }

            if proba_pos is not None:
                # Brier score (para classificação)
                y_bin = (y_test > 0).astype(int)
                try:
                    metricas["brier"] = float(brier_score_loss(y_bin, proba_pos))
                except Exception:
                    pass
                try:
                    metricas["log_loss"] = float(log_loss(y_bin, proba_pos, labels=[0, 1]))
                except Exception:
                    pass

            resultados_folds.append(metricas)
        except Exception as exc:
            resultados_folds.append({"fold": fold, "erro": str(exc)})

    # Agregação
    mse_vals = [f["mse"] for f in resultados_folds if "mse" in f]
    r2_vals = [f["r2"] for f in resultados_folds if "r2" in f]
    brier_vals = [f["brier"] for f in resultados_folds if "brier" in f]

    agregado = {
        "n_folds": len(resultados_folds),
        "mse_medio": float(np.mean(mse_vals)) if mse_vals else None,
        "r2_medio": float(np.mean(r2_vals)) if r2_vals else None,
        "brier_medio": float(np.mean(brier_vals)) if brier_vals else None,
        "folds": resultados_folds,
    }
    return agregado


def detectar_anomalias(
    X: np.ndarray, contaminacao: float = 0.05
) -> np.ndarray:
    """Detecta anomalias via Isolation Forest.

    Retorna array de -1 (anomalia) ou 1 (normal).
    """
    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or len(X) < 10:
        return np.array([])
    iso = IsolationForest(contamination=contaminacao, random_state=42)
    return iso.fit_predict(X)


def clustering_kmeans(X: np.ndarray, n_clusters: int = 5) -> dict[str, Any]:
    """Clustering K-Means sobre features."""
    from sklearn.cluster import KMeans

    X = np.asarray(X, dtype=float)
    if X.ndim != 2 or len(X) < n_clusters:
        return {"erro": "dados_insuficientes"}
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = km.fit_predict(X)
    return {
        "labels": labels.tolist(),
        "centros": km.cluster_centers_.tolist(),
        "inertia": float(km.inertia_),
        "n_clusters": n_clusters,
    }


def calcular_expectativa_financeira(
    prob_ganho: float,
    ganho_medio: float,
    prob_perda: float,
    perda_media: float,
    custos: float = 0.0,
) -> float:
    """Calcula expectativa matemática líquida.

    Expectativa = P(ganho) × ganho_medio − P(perda) × perda_media − custos
    """
    return prob_ganho * ganho_medio - prob_perda * perda_media - custos


def calibracao_probabilistica(
    y_true: np.ndarray, y_proba: np.ndarray, n_bins: int = 10
) -> dict[str, Any]:
    """Calcula métricas de calibração probabilística.

    Retorna: Brier score, ECE (Expected Calibration Error), bins de confiança.
    """
    y = np.asarray(y_true, dtype=float)
    p = np.asarray(y_proba, dtype=float)
    n = len(y)
    if n == 0:
        return {"erro": "amostra_vazia"}

    brier = float(np.mean((p - y) ** 2))

    # Expected Calibration Error (ECE)
    bins = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    bin_data = []
    for i in range(n_bins):
        mask = (p >= bins[i]) & (p < bins[i + 1])
        if i == n_bins - 1:
            mask = (p >= bins[i]) & (p <= bins[i + 1])
        if mask.sum() == 0:
            bin_data.append({"bin": i, "n": 0, "confianca": 0.0, "acuracia": 0.0})
            continue
        conf = float(np.mean(p[mask]))
        acc = float(np.mean(y[mask]))
        ece += (mask.sum() / n) * abs(conf - acc)
        bin_data.append({"bin": i, "n": int(mask.sum()), "confianca": conf, "acuracia": acc})

    return {
        "brier_score": brier,
        "ece": float(ece),
        "n_bins": n_bins,
        "bins": bin_data,
    }
