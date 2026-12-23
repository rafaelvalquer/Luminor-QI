"""Módulo de gestão matemática de risco (V6 — Fase 8).

Implementa:
- Fixed Fractional, Volatility Targeting
- Fractional Kelly (conservador)
- Risk Parity, Equal Risk Contribution
- Minimum Variance
- Mean-Variance Optimization (Markowitz)
- Hierarchical Risk Parity (López de Prado)
- CVaR Optimization
- Black-Litterman (simplificado)

Referências:
- Kelly (1956): Kelly Criterion
- Markowitz (1952): Portfolio Selection
- Maillard et al. (2010): Equal Risk Contribution
- López de Prado (2016): Hierarchical Risk Parity
- Rockafellar & Uryasev (2000): CVaR Optimization
- Black & Litterman (1992): Global Portfolio Optimization
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import optimize
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform


def fixed_fractional(
    capital: float, risco_por_trade: float, preco_entrada: float, stop_loss: float
) -> int:
    """Dimensionamento por fração fixa do capital.

    Retorna quantidade de ações a comprar.
    risco_por_trade: fração do capital a arriscar (ex: 0.01 = 1%).
    """
    if preco_entrada <= 0 or stop_loss <= 0 or capital <= 0:
        return 0
    risco_por_acao = abs(preco_entrada - stop_loss)
    if risco_por_acao <= 0:
        return 0
    capital_risco = capital * risco_por_trade
    qtd = int(capital_risco / risco_por_acao)
    return max(0, qtd)


def volatility_targeting(
    retornos: np.ndarray, vol_alvo: float = 0.15, janela: int = 20
) -> float:
    """Calcula fator de alavancagem para atingir volatilidade alvo.

    Retorna multiplicador (1.0 = sem alavancagem).
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < janela:
        return 1.0
    vol_atual = float(np.std(r[-janela:], ddof=1))
    if vol_atual <= 0:
        return 1.0
    # Volatilidade anualizada (assumindo 252 dias de trading)
    vol_anual = vol_atual * math.sqrt(252)
    if vol_anual <= 0:
        return 1.0
    fator = vol_alvo / vol_anual
    # Limitar a 2x para segurança
    return float(min(fator, 2.0))


def fractional_kelly(
    prob_ganho: float, ganho_medio: float, perda_media: float, fracao: float = 0.25
) -> float:
    """Kelly Criterion fracionário (conservador).

    f* = (p * b - q) / b, onde b = ganho/perda, p = prob ganho, q = prob perda.
    Retorna fração do capital a investir (limitada a 0.25 do Kelly integral).
    """
    if prob_ganho <= 0 or prob_ganho >= 1 or ganho_medio <= 0 or perda_media <= 0:
        return 0.0
    p = prob_ganho
    q = 1 - p
    b = ganho_medio / perda_media  # ratio ganho/perda
    kelly = (p * b - q) / b
    # Limitar a [0, 1]
    kelly = max(0.0, min(kelly, 1.0))
    # Aplicar fração conservadora
    return float(kelly * fracao)


def risk_parity(pesos: np.ndarray, cov: np.ndarray) -> np.ndarray:
    """Risk Parity: equaliza contribuição de risco de cada ativo.

    w_i ∝ 1/σ_i (simplificado, sem covariância).
    Para versão completa, usar equal_risk_contribution.
    """
    cov = np.asarray(cov, dtype=float)
    if cov.ndim != 2:
        return np.array([])
    n = cov.shape[0]
    vols = np.sqrt(np.diag(cov))
    vols = np.where(vols > 0, vols, 1.0)
    w = 1.0 / vols
    w = w / np.sum(w)
    return w


def equal_risk_contribution(cov: np.ndarray, max_iter: int = 1000) -> np.ndarray:
    """Equal Risk Contribution (Maillard et al. 2010).

    Minimiza a diferença entre contribuições de risco.
    w_i * (Σw)_i = constante para todos i.

    Usa otimização numérica (SLSQP).
    """
    cov = np.asarray(cov, dtype=float)
    if cov.ndim != 2:
        return np.array([])
    n = cov.shape[0]
    if n == 0:
        return np.array([])

    def objetivo(w):
        port_var = w @ cov @ w
        if port_var <= 0:
            return 1e10
        # Contribuição de risco de cada ativo
        contrib = w * (cov @ w)
        # Minimizar desvio da contribuição média
        target = port_var / n
        return float(np.sum((contrib - target) ** 2))

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    bounds = [(1e-6, 1.0)] * n
    w0 = np.ones(n) / n

    try:
        res = optimize.minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints, options={"maxiter": max_iter})
        w = res.x
        w = np.where(w > 0, w, 0)
        s = np.sum(w)
        if s > 0:
            w = w / s
        return w
    except Exception:
        return np.ones(n) / n


def minimum_variance(cov: np.ndarray) -> np.ndarray:
    """Portfólio de variância mínima.

    Minimiza w'Σw sujeito a sum(w) = 1, w >= 0.
    """
    cov = np.asarray(cov, dtype=float)
    if cov.ndim != 2:
        return np.array([])
    n = cov.shape[0]
    if n == 0:
        return np.array([])

    def objetivo(w):
        return float(w @ cov @ w)

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    bounds = [(0.0, 1.0)] * n
    w0 = np.ones(n) / n

    try:
        res = optimize.minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
        w = res.x
        w = np.where(w > 0, w, 0)
        s = np.sum(w)
        if s > 0:
            w = w / s
        return w
    except Exception:
        return np.ones(n) / n


def mean_variance_optimization(
    retornos_esperados: np.ndarray,
    cov: np.ndarray,
    lambda_risco: float = 1.0,
    vol_max: float | None = None,
) -> np.ndarray:
    """Otimização média-variância (Markowitz).

    Maximiza: μ'w - λ * w'Σw
    Sujeito a: sum(w) = 1, w >= 0, e opcionalmente vol(w) <= vol_max.
    """
    mu = np.asarray(retornos_esperados, dtype=float)
    cov = np.asarray(cov, dtype=float)
    n = len(mu)
    if n == 0 or cov.shape != (n, n):
        return np.array([])

    def objetivo(w):
        retorno = float(mu @ w)
        risco = float(w @ cov @ w)
        return -(retorno - lambda_risco * risco)

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    if vol_max is not None:
        constraints.append({"type": "ineq", "fun": lambda w: vol_max - math.sqrt(max(w @ cov @ w, 0))})

    bounds = [(0.0, 1.0)] * n
    w0 = np.ones(n) / n

    try:
        res = optimize.minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
        w = res.x
        w = np.where(w > 0, w, 0)
        s = np.sum(w)
        if s > 0:
            w = w / s
        return w
    except Exception:
        return np.ones(n) / n


def hierarchical_risk_parity(cov: np.ndarray) -> np.ndarray:
    """Hierarchical Risk Parity (López de Prado 2016).

    1. Calcular matriz de correlação e distância.
    2. Clustering hierárquico.
    3. Quasi-diagonalização.
    4. Alocação recursiva de risco.

    Retorna pesos.
    """
    cov = np.asarray(cov, dtype=float)
    if cov.ndim != 2:
        return np.array([])
    n = cov.shape[0]
    if n == 0:
        return np.array([])
    if n == 1:
        return np.array([1.0])

    # Correlação
    vols = np.sqrt(np.diag(cov))
    vols = np.where(vols > 0, vols, 1.0)
    corr = cov / np.outer(vols, vols)
    corr = np.clip(corr, -1, 1)

    # Distância
    dist = np.sqrt(0.5 * (1 - corr))
    # Converter para formato condensed
    dist_condensed = squareform(dist, checks=False)

    # Clustering hierárquico
    link = linkage(dist_condensed, method="single")

    # Quasi-diagonalização: ordenar ativos
    sort_idx = _quasi_diag(link, n)

    # Alocação recursiva
    w = np.ones(n)
    items = [sort_idx]
    while items:
        items = _bisect(items, cov, w)

    return w / np.sum(w)


def _quasi_diag(link: np.ndarray, n: int) -> list[int]:
    """Quasi-diagonalização: ordena ativos conforme clustering."""
    link = link.copy()
    sort_idx = []

    def _get_items(cluster_id, n_items):
        if cluster_id < n_items:
            return [cluster_id]
        else:
            left = int(link[cluster_id - n_items, 0])
            right = int(link[cluster_id - n_items, 1])
            return _get_items(left, n_items) + _get_items(right, n_items)

    return _get_items(2 * n - 2, n)


def _bisect(items: list, cov: np.ndarray, w: np.ndarray) -> list:
    """Alocação recursiva de risco (bisecção)."""
    new_items = []
    for cluster in items:
        if len(cluster) <= 1:
            continue
        # Dividir cluster em dois
        mid = len(cluster) // 2
        left = cluster[:mid]
        right = cluster[mid:]

        # Variância de cada sub-cluster
        cov_left = cov[np.ix_(left, left)]
        cov_right = cov[np.ix_(right, right)]
        var_left = _cluster_var(cov_left)
        var_right = _cluster_var(cov_right)

        # Alocação de peso
        alpha = 1 - var_left / (var_left + var_right) if (var_left + var_right) > 0 else 0.5
        w[left] *= alpha
        w[right] *= (1 - alpha)

        if len(left) > 1:
            new_items.append(left)
        if len(right) > 1:
            new_items.append(right)

    return new_items


def _cluster_var(cov: np.ndarray) -> float:
    """Variância de um cluster (1'Σ1)."""
    ones = np.ones(cov.shape[0])
    return float(ones @ cov @ ones)


def cvar_optimization(
    retornos_matrix: np.ndarray,
    alpha: float = 0.05,
    lambda_risco: float = 1.0,
) -> np.ndarray:
    """Otimização de CVaR (Conditional Value at Risk).

    Minimiza CVaR (perda esperada no pior α% dos cenários).
    """
    X = np.asarray(retornos_matrix, dtype=float)
    if X.ndim != 2 or X.shape[0] < 2:
        return np.array([])
    n_obs, n_assets = X.shape

    def objetivo(w):
        # Retornos do portfólio
        port_ret = X @ w
        # VaR no nível alpha
        var_threshold = np.quantile(port_ret, alpha)
        # CVaR = média dos retornos abaixo do VaR
        cvar = np.mean(port_ret[port_ret <= var_threshold]) if np.sum(port_ret <= var_threshold) > 0 else var_threshold
        # Maximizar retorno, minimizar CVaR
        retorno_medio = np.mean(port_ret)
        return -(retorno_medio - lambda_risco * (-cvar))

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1.0}]
    bounds = [(0.0, 1.0)] * n_assets
    w0 = np.ones(n_assets) / n_assets

    try:
        res = optimize.minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
        w = res.x
        w = np.where(w > 0, w, 0)
        s = np.sum(w)
        if s > 0:
            w = w / s
        return w
    except Exception:
        return np.ones(n_assets) / n_assets


def black_litterman(
    cov: np.ndarray,
    retornos_mercado: np.ndarray,
    views: list[dict[str, Any]] | None = None,
    tau: float = 0.05,
) -> np.ndarray:
    """Black-Litterman (simplificado).

    Combina retornos de equilíbrio do mercado com views do investidor.
    Retorna retornos esperados ajustados.

    views: lista de dicts com {"ativos": [indices], "retorno": float, "confianca": float}
    """
    cov = np.asarray(cov, dtype=float)
    n = cov.shape[0]
    if n == 0:
        return np.array([])

    # Retornos de equilíbrio (pi = delta * Sigma * w_mercado)
    delta = 2.5  # coeficiente de aversão ao risco
    w_mercado = np.ones(n) / n  # equal weight como proxy
    pi = delta * cov @ w_mercado

    if not views:
        return pi

    # Incorporar views
    # P * mu = Q (views)
    P = np.zeros((len(views), n))
    Q = np.zeros(len(views))
    Omega = np.zeros((len(views), len(views)))

    for i, view in enumerate(views):
        ativos = view.get("ativos", [])
        for a in ativos:
            P[i, a] = 1.0 / len(ativos)
        Q[i] = view.get("retorno", 0.0)
        confianca = view.get("confianca", 0.5)
        Omega[i, i] = (1.0 / confianca - 1.0) * (P[i] @ cov @ P[i])

    # BL formula: mu_BL = [(tau*Sigma)^-1 + P' * Omega^-1 * P]^-1 * [(tau*Sigma)^-1 * pi + P' * Omega^-1 * Q]
    tau_sigma = tau * cov
    try:
        tau_sigma_inv = np.linalg.inv(tau_sigma)
        omega_inv = np.linalg.inv(Omega + 1e-10 * np.eye(len(views)))
        mu_bl = np.linalg.solve(
            tau_sigma_inv + P.T @ omega_inv @ P,
            tau_sigma_inv @ pi + P.T @ omega_inv @ Q,
        )
        return mu_bl
    except np.linalg.LinAlgError:
        return pi


def metricas_portfolio(pesos: np.ndarray, retornos_matrix: np.ndarray) -> dict[str, Any]:
    """Calcula métricas de um portfólio.

    Retorna: retorno esperado, volatilidade, Sharpe, Herfindahl.
    """
    w = np.asarray(pesos, dtype=float)
    R = np.asarray(retornos_matrix, dtype=float)
    if R.ndim != 2 or len(w) != R.shape[1]:
        return {"erro": "dimensao_incorreta"}

    retornos_port = R @ w
    retorno_medio = float(np.mean(retornos_port))
    vol = float(np.std(retornos_port, ddof=1))
    sharpe = retorno_medio / vol if vol > 0 else 0.0
    herfindahl = float(np.sum(w ** 2))

    return {
        "retorno_medio": retorno_medio,
        "volatilidade": vol,
        "sharpe": sharpe,
        "herfindahl": herfindahl,
        "n_ativos": len(w),
        "pesos_nao_zero": int(np.sum(w > 1e-6)),
    }
