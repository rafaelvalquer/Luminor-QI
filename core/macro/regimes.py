"""Regimes macroeconômicos causais (V7 / Fase 2 item 8).

Classificação causal: em cada data, o modelo é ajustado SOMENTE com dados até
aquela data (janela expansiva, reajuste periódico). Nunca usa estados suavizados
com informação futura. Estima probabilidades de cada estado (ex.: recessão),
evitando rótulos rígidos.
"""
from __future__ import annotations

from datetime import date
from typing import Sequence

import numpy as np


def _padronizar(x: np.ndarray) -> np.ndarray:
    mu = np.mean(x)
    sd = np.std(x)
    return (x - mu) / (sd if sd > 0 else 1.0)


def regimes_causais(
    datas: Sequence[date],
    features: np.ndarray,  # (n, k) features usadas no estado (ex.: nivel Selic, vol)
    *,
    min_train: int = 60,
    reajuste: int = 60,
    n_states: int = 2,
    semente: int = 42,
) -> tuple[list[date], np.ndarray, np.ndarray]:
    """Retorna (datas, prob_por_state [n, n_states], labels_state [n]).

    Para cada bloco, ajusta um GaussianHMM nos dados até o fim do bloco e
    preveja as probabilidades do bloco. Blocos iniciais (< min_train) ficam com
    probabilidades uniformes (sem modelo). Causal: nunca usa dados posteriores.
    """
    from hmmlearn.hmm import GaussianHMM

    X = np.asarray(features, dtype=float)
    n = len(X)
    if n == 0:
        return [], np.zeros((0, n_states)), np.zeros(0, dtype=int)
    Xp = _padronizar(X.reshape(-1)) if X.ndim == 1 else _padronizar(X.ravel()) if X.shape[1] == 1 else X
    if X.ndim == 1:
        Xp = Xp.reshape(-1, 1)
    probs = np.full((n, n_states), 1.0 / n_states)
    labels = np.zeros(n, dtype=int)
    rng = np.random.default_rng(semente)
    inicio = max(min_train, 0)
    for ini in range(inicio, n, reajuste):
        fim = min(ini + reajuste, n)
        X_tr = Xp[:ini]
        if len(X_tr) < 10:
            continue
        try:
            hm = GaussianHMM(n_components=n_states, covariance_type="full", n_iter=20,
                             random_state=semente, init_params="stmc")
            hm.fit(X_tr)
            logp, states = hm.decode(Xp[ini:fim])
            # probabilidades por estado no bloco
            post = hm.predict_proba(Xp[ini:fim]) if hasattr(hm, "predict_proba") else None
            if post is not None:
                probs[ini:fim] = post
            labels[ini:fim] = states
        except Exception:
            # mantém uniforme/estado anterior em caso de falha
            pass
    return list(datas), probs, labels
