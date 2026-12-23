"""Módulo de análise multivariável e arbitragem estatística (V6 — Fase 4).

Implementa, sem dependência de statsmodels:
- Correlação de Pearson, Spearman, Kendall
- Correlação dinâmica (rolling)
- PCA (via SVD do numpy)
- Cointegração (Engle-Granger via regressão OLS + ADF nos resíduos)
- Ornstein-Uhlenbeck (half-life de reversão à média)
- Pairs trading (spread, z-score, sinais)

Referências:
- Engle & Granger (1987): Cointegration and Error Correction
- Johansen (1991): Cointegration Vectors
- Vidyamurthy (2004): Pairs Trading
- Chan (2013): Algorithmic Trading
- Ledoit & Wolf (2004): Shrinkage de covariância
- Jolliffe (2002): PCA
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats

from core.research.estatistica import adf_test


def correlacao_pearson(x: np.ndarray, y: np.ndarray) -> float:
    """Correlação de Pearson entre duas séries."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = min(len(x), len(y))
    if n < 3:
        return 0.0
    x = x[:n]
    y = y[:n]
    sx = np.std(x, ddof=1)
    sy = np.std(y, ddof=1)
    if sx <= 0 or sy <= 0:
        return 0.0
    return float(np.corrcoef(x, y)[0, 1])


def correlacao_spearman(x: np.ndarray, y: np.ndarray) -> float:
    """Correlação de Spearman (rank-based)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = min(len(x), len(y))
    if n < 3:
        return 0.0
    rho, _ = stats.spearmanr(x[:n], y[:n])
    return float(rho) if np.isfinite(rho) else 0.0


def correlacao_kendall(x: np.ndarray, y: np.ndarray) -> float:
    """Correlação de Kendall (tau)."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = min(len(x), len(y))
    if n < 3:
        return 0.0
    tau, _ = stats.kendalltau(x[:n], y[:n])
    return float(tau) if np.isfinite(tau) else 0.0


def correlacao_dinamica(x: np.ndarray, y: np.ndarray, janela: int = 60) -> np.ndarray:
    """Correlação de Pearson rolling (dinâmica) entre duas séries.

    Retorna array de correlações para cada posição da janela.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = min(len(x), len(y))
    x = x[:n]
    y = y[:n]
    if n < janela:
        return np.array([])

    corrs = []
    for i in range(janela, n + 1):
        xi = x[i - janela:i]
        yi = y[i - janela:i]
        sx = np.std(xi, ddof=1)
        sy = np.std(yi, ddof=1)
        if sx <= 0 or sy <= 0:
            corrs.append(0.0)
        else:
            corrs.append(float(np.corrcoef(xi, yi)[0, 1]))
    return np.array(corrs)


def pca_analise(matriz: np.ndarray, n_componentes: int = 5) -> dict[str, Any]:
    """Análise de Componentes Principais (PCA) via SVD.

    Parâmetros:
    - matriz: (n_amostras, n_features) — dados já centralizados/normalizados
    - n_componentes: número de componentes a reter

    Retorna variância explicada, componentes principais e scores.
    """
    X = np.asarray(matriz, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2:
        return {"erro": "dados_insuficientes"}

    # Centralizar
    Xc = X - np.mean(X, axis=0)
    # SVD
    try:
        U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
    except np.linalg.LinAlgError:
        return {"erro": "svd_falhou"}

    # Variância explicada
    var_total = np.sum(S ** 2)
    var_explicada = (S ** 2) / var_total if var_total > 0 else np.zeros_like(S)
    var_acumulada = np.cumsum(var_explicada)

    n_comp = min(n_componentes, len(S))
    return {
        "variancia_explicada": var_explicada[:n_comp].tolist(),
        "variancia_acumulada": var_acumulada[:n_comp].tolist(),
        "componentes": Vt[:n_comp].tolist(),
        "scores": (U[:, :n_comp] * S[:n_comp]).tolist(),
        "n_amostras": X.shape[0],
        "n_features": X.shape[1],
        "n_componentes_retidos": n_comp,
    }


def cointegracao_engle_granger(
    y: np.ndarray, x: np.ndarray
) -> dict[str, Any]:
    """Teste de cointegração de Engle-Granger (1987).

    Regressão OLS: y = α + β*x + ε
    Teste ADF nos resíduos ε.

    H0: não cointegrados (resíduos têm raiz unitária).
    Retorna estatística, p-valor, beta (hedge ratio), half-life.
    """
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    n = min(len(y), len(x))
    if n < 20:
        return {"erro": "amostra_insuficiente"}

    y = y[:n]
    x = x[:n]

    # Regressão OLS: y = α + β*x
    X = np.column_stack([np.ones(n), x])
    try:
        beta = np.linalg.lstsq(X, y, rcond=None)[0]
    except np.linalg.LinAlgError:
        return {"erro": "regressao_falhou"}

    residuos = y - X @ beta
    adf_res = adf_test(residuos)

    # Half-life de reversão à média (Ornstein-Uhlenbeck)
    hl = half_life_reversao(residuos)

    return {
        "alpha": float(beta[0]),
        "beta": float(beta[1]),
        "adf_estatistica": adf_res.get("estatistica"),
        "adf_p_valor": adf_res.get("p_valor"),
        "cointegrado": bool(adf_res.get("estacionaria", False)),
        "half_life": hl,
        "residuos": residuos.tolist(),
    }


def half_life_reversao(spread: np.ndarray) -> float:
    """Calcula half-life de reversão à média via Ornstein-Uhlenbeck.

    Modelo: Δspread_t = α + β*spread_{t-1} + ε
    Half-life = -ln(2) / β (se β < 0).

    Retorna half-life em períodos. Inf se não há reversão.
    """
    s = np.asarray(spread, dtype=float)
    n = len(s)
    if n < 10:
        return float("inf")

    # Δspread_t = spread_t - spread_{t-1}
    delta = np.diff(s)
    s_lag = s[:-1]

    # Regressão: Δspread = α + β*spread_{t-1}
    X = np.column_stack([np.ones(len(delta)), s_lag])
    try:
        beta = np.linalg.lstsq(X, delta, rcond=None)[0]
    except np.linalg.LinAlgError:
        return float("inf")

    beta_coef = beta[1]
    if beta_coef >= 0:
        return float("inf")  # Sem reversão à média
    hl = -math.log(2) / beta_coef
    return float(hl) if hl > 0 and np.isfinite(hl) else float("inf")


def zscore_spread(spread: np.ndarray, janela: int = 60) -> np.ndarray:
    """Calcula z-score rolling do spread (causal).

    z_t = (spread_t - mean(spread_{t-janela:t})) / std(spread_{t-janela:t})
    """
    s = np.asarray(spread, dtype=float)
    n = len(s)
    if n < janela:
        return np.array([])

    z = np.zeros(n)
    for i in range(janela, n):
        janela_spread = s[i - janela:i]
        media = np.mean(janela_spread)
        desvio = np.std(janela_spread, ddof=1)
        if desvio > 0:
            z[i] = (s[i] - media) / desvio
        else:
            z[i] = 0.0
    return z


def sinal_pairs_trading(
    spread: np.ndarray, janela: int = 60, entrada: float = 2.0, saida: float = 0.5
) -> np.ndarray:
    """Gera sinais de pairs trading baseado em z-score do spread.

    Sinal:
    - +1 (comprar spread): z < -entrada
    - -1 (vender spread): z > entrada
    - 0 (neutro/saída): |z| < saida

    Retorna array de sinais (-1, 0, +1).
    """
    z = zscore_spread(spread, janela)
    n = len(z)
    sinais = np.zeros(n, dtype=int)
    for i in range(n):
        if z[i] < -entrada:
            sinais[i] = 1  # comprar spread (spread muito baixo)
        elif z[i] > entrada:
            sinais[i] = -1  # vender spread (spread muito alto)
        elif abs(z[i]) < saida:
            sinais[i] = 0  # saída
    return sinais


def matriz_correlacao(retornos_matrix: np.ndarray) -> np.ndarray:
    """Calcula matriz de correlação de Pearson entre séries de retornos.

    Parâmetros:
    - retornos_matrix: (n_observacoes, n_ativos)

    Retorna matriz (n_ativos, n_ativos).
    """
    X = np.asarray(retornos_matrix, dtype=float)
    if X.ndim != 2:
        return np.array([])
    # Transpor para (n_ativos, n_obs) e calcular correlação
    return np.corrcoef(X, rowvar=False)


def shrinkage_covariancia(retornos_matrix: np.ndarray, delta: float = 0.5) -> np.ndarray:
    """Estimador de covariância com shrinkage (Ledoit-Wolf simplificado).

    Sigma_shrunk = (1 - delta) * Sigma_sample + delta * (tr(Sigma)/n) * I

    Parâmetros:
    - retornos_matrix: (n_observacoes, n_ativos)
    - delta: fator de shrinkage (0 = amostra, 1 = identidade escalada)
    """
    X = np.asarray(retornos_matrix, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2:
        return np.array([])
    S = np.cov(X, rowvar=False)
    if S.ndim == 0:
        S = S.reshape(1, 1)
    n = S.shape[0]
    mu = np.trace(S) / n
    S_shrunk = (1 - delta) * S + delta * mu * np.eye(n)
    return S_shrunk
