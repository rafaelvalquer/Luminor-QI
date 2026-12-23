"""Módulo de identificação de regimes de mercado (V6 — Fase 3).

Implementa, sem dependência de hmmlearn/ruptures:
- Regime classification via clustering (K-Means, GMM) sobre features de volatilidade/tendência
- Entropia de Shannon, Permutation Entropy
- Expoente de Hurst (já em estatistica.py)
- DFA (já em estatistica.py)
- Change point detection via CUSUM

Referências:
- Rabiner (1989): HMM
- Page (1954): CUSUM
- Shannon (1948): Entropia
- Bandt & Pompe (2002): Permutation Entropy
- Hurst (1951): Expoente de Hurst
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.mixture import GaussianMixture

from core.research.estatistica import (
    dfa,
    hurst_exponent,
    volatilidade_realizada,
)


def entropia_shannon(probabilidades: np.ndarray) -> float:
    """Calcula entropia de Shannon: H = -sum(p_i * log2(p_i)).

    Probabilidades devem somar 1. Valores zero contribuem 0.
    """
    p = np.asarray(probabilidades, dtype=float)
    p = p[p > 0]
    if len(p) == 0:
        return 0.0
    return float(-np.sum(p * np.log2(p)))


def entropia_permutacao(serie: np.ndarray, ordem: int = 3, atraso: int = 1) -> float:
    """Calcula Permutation Entropy (Bandt & Pompe 2002).

    Mede a complexidade/aleatoriedade de uma série temporal.
    Valores próximos de 1: série aleatória (alta entropia).
    Valores próximos de 0: série determinística (baixa entropia).

    Parâmetros:
    - ordem: tamanho do padrão de permutação (tipicamente 3-7)
    - atraso: atraso entre elementos do padrão
    """
    x = np.asarray(serie, dtype=float)
    n = len(x)
    if n < ordem * atraso + 1:
        return 0.0

    # Contar padrões de permutação
    padroes = {}
    for i in range(n - (ordem - 1) * atraso):
        janela = x[i:i + ordem * atraso:atraso]
        # Ranking (ordem de magnitude)
        ranks = tuple(np.argsort(janela))
        padroes[ranks] = padroes.get(ranks, 0) + 1

    # Probabilidades
    total = sum(padroes.values())
    probs = np.array([v / total for v in padroes.values()])
    # Normalizar pela entropia máxima (log2(factorial(ordem)))
    h_max = math.log2(math.factorial(ordem))
    h = entropia_shannon(probs)  # já em bits (log2)
    return float(h / h_max) if h_max > 0 else 0.0


def cusum_change_points(serie: np.ndarray, threshold: float = 3.0) -> list[int]:
    """Detecta pontos de mudança via CUSUM (Page 1954).

    Retorna índices onde a série apresenta mudança estrutural significativa.
    threshold: número de desvios padrão para considerar mudança.
    """
    x = np.asarray(serie, dtype=float)
    n = len(x)
    if n < 10:
        return []

    media = np.mean(x)
    desvio = np.std(x, ddof=1)
    if desvio <= 0:
        return []

    # CUSUM positivo e negativo
    s_pos = np.zeros(n)
    s_neg = np.zeros(n)
    for i in range(1, n):
        s_pos[i] = max(0, s_pos[i - 1] + (x[i] - media) / desvio - 0.5)
        s_neg[i] = max(0, s_neg[i - 1] - (x[i] - media) / desvio - 0.5)

    # Detectar pontos onde CUSUM excede threshold
    pontos = []
    for i in range(1, n):
        if s_pos[i] > threshold or s_neg[i] > threshold:
            if not pontos or i - pontos[-1] > 5:
                pontos.append(i)
    return pontos


def features_regime(retornos: np.ndarray, janela: int = 20) -> np.ndarray:
    """Constrói features para classificação de regime.

    Features por ponto temporal:
    - Volatilidade realizada (janela móvel)
    - Retorno acumulado na janela
    - Hurst (estimado na janela)
    - Entropia de permutação (janela móvel)

    Retorna array (n_samples, n_features).
    """
    r = np.asarray(retornos, dtype=float)
    n = len(r)
    if n < janela + 5:
        return np.array([])

    vol = volatilidade_realizada(r, janela)
    n_vol = len(vol)

    features = []
    for i in range(n_vol):
        idx = i + janela - 1
        janela_ret = r[i:i + janela]
        ret_acum = np.sum(janela_ret)
        h = hurst_exponent(janela_ret, max_lag=min(10, janela // 2))
        perm_ent = entropia_permutacao(janela_ret, ordem=3)
        features.append([vol[i], ret_acum, h, perm_ent])

    return np.array(features)


def classificar_regimes_kmeans(
    retornos: np.ndarray, n_regimes: int = 4, janela: int = 20
) -> dict[str, Any]:
    """Classifica regimes de mercado via K-Means clustering.

    Regimes típicos: tendência alta, tendência baixa, lateralização, alta volatilidade.

    Retorna labels, centros dos clusters e features.
    """
    feats = features_regime(retornos, janela)
    if len(feats) == 0:
        return {"erro": "dados_insuficientes"}

    kmeans = KMeans(n_clusters=n_regimes, random_state=42, n_init=10)
    labels = kmeans.fit_predict(feats)

    # Mapear clusters para nomes interpretáveis baseado nos centros
    centros = kmeans.cluster_centers_
    # Ordenar por volatilidade (coluna 0)
    ordem = np.argsort(centros[:, 0])
    nomes = ["baixa_vol", "media_vol", "alta_vol", "muito_alta_vol"]
    if n_regimes == 4:
        mapeamento = {ordem[i]: nomes[i] for i in range(n_regimes)}
    else:
        mapeamento = {i: f"regime_{i}" for i in range(n_regimes)}

    labels_nomeados = [mapeamento.get(int(l), f"regime_{l}") for l in labels]

    return {
        "labels": labels.tolist(),
        "labels_nomeados": labels_nomeados,
        "centros": centros.tolist(),
        "n_amostras": len(feats),
        "n_regimes": n_regimes,
    }


def classificar_regimes_gmm(
    retornos: np.ndarray, n_regimes: int = 4, janela: int = 20
) -> dict[str, Any]:
    """Classifica regimes via Gaussian Mixture Model (probabilístico).

    Retorna probabilidades de pertencimento a cada regime.
    """
    feats = features_regime(retornos, janela)
    if len(feats) == 0:
        return {"erro": "dados_insuficientes"}

    gmm = GaussianMixture(n_components=n_regimes, random_state=42, n_init=5)
    gmm.fit(feats)
    probs = gmm.predict_proba(feats)
    labels = gmm.predict(feats)

    return {
        "labels": labels.tolist(),
        "probabilidades": probs.tolist(),
        "pesos": gmm.weights_.tolist(),
        "medias": gmm.means_.tolist(),
        "n_amostras": len(feats),
        "n_regimes": n_regimes,
        "bic": float(gmm.bic(feats)),
        "aic": float(gmm.aic(feats)),
    }


def resumo_regime(retornos: np.ndarray) -> dict[str, Any]:
    """Resumo completo de análise de regime para uma série de retornos."""
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]

    return {
        "n": len(r),
        "entropia_permutacao": entropia_permutacao(r, ordem=3),
        "entropia_permutacao_ordem5": entropia_permutacao(r, ordem=5),
        "hurst": hurst_exponent(r),
        "dfa": dfa(r),
        "cusum_change_points": cusum_change_points(r, threshold=3.0),
        "n_change_points": len(cusum_change_points(r, threshold=3.0)),
        "kmeans_4": classificar_regimes_kmeans(r, n_regimes=4),
        "gmm_4": classificar_regimes_gmm(r, n_regimes=4),
    }
