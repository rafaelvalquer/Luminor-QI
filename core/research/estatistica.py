"""Módulo de estatística descritiva e inferência para pesquisa quantitativa V6.

Implementa, sem dependência de statsmodels/arch/hmmlearn, as análises
estatísticas fundamentais para a pesquisa de vantagens estatísticas em
séries de retornos de ativos da B3.

Todas as funções são causais e operam apenas sobre dados passados.

Referências (ver docs/research/SCIENTIFIC_RESEARCH_CATALOG.md):
- Cont (2001): estilized facts dos retornos.
- Mandelbrot (1963): caudas pesadas.
- Lo & MacKinlay (1988): Variance Ratio Test.
- Dickey & Fuller (1979): ADF.
- Kwiatkowski et al. (1992): KPSS.
- Ljung & Box (1978): Ljung-Box.
- Hurst (1951): expoente de Hurst.
- Peng et al. (1994): DFA.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats


def retornos_log(precos: np.ndarray) -> np.ndarray:
    """Calcula retornos logarítmicos causais: r_t = ln(P_t / P_{t-1}).

    Sem look-ahead: usa apenas preços passados.
    """
    precos = np.asarray(precos, dtype=float)
    if len(precos) < 2:
        return np.array([], dtype=float)
    return np.diff(np.log(precos))


def estatisticas_descritivas(retornos: np.ndarray) -> dict[str, float]:
    """Calcula estatísticas descritivas básicas dos retornos.

    Inclui: média, desvio padrão, assimetria (skewness), curtose (kurtosis
    excessiva), mínimo, máximo, quantis (5%, 25%, 50%, 75%, 95%).
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) == 0:
        return {}
    return {
        "n": len(r),
        "media": float(np.mean(r)),
        "desvio_padrao": float(np.std(r, ddof=1)) if len(r) > 1 else 0.0,
        "assimetria": float(stats.skew(r, bias=False)),
        "curtose_excessiva": float(stats.kurtosis(r, fisher=True, bias=False)),
        "minimo": float(np.min(r)),
        "maximo": float(np.max(r)),
        "q05": float(np.quantile(r, 0.05)),
        "q25": float(np.quantile(r, 0.25)),
        "q50": float(np.quantile(r, 0.50)),
        "q75": float(np.quantile(r, 0.75)),
        "q95": float(np.quantile(r, 0.95)),
    }


def teste_normalidade_jarque_bera(retornos: np.ndarray) -> dict[str, Any]:
    """Teste de normalidade de Jarque-Bera.

    H0: os dados são normalmente distribuídos.
    Retorna estatística JB, p-valor e conclusão.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 8:
        return {"estatistica": None, "p_valor": None, "normal": None, "erro": "amostra_insuficiente"}
    jb, p = stats.jarque_bera(r)
    return {
        "estatistica": float(jb),
        "p_valor": float(p),
        "normal": bool(p > 0.05),
    }


def teste_normalidade_shapiro(retornos: np.ndarray) -> dict[str, Any]:
    """Teste de normalidade de Shapiro-Wilk (amostras pequenas, n < 5000)."""
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 3 or len(r) > 5000:
        return {"estatistica": None, "p_valor": None, "normal": None, "erro": "amostra_fora_do_range"}
    w, p = stats.shapiro(r)
    return {
        "estatistica": float(w),
        "p_valor": float(p),
        "normal": bool(p > 0.05),
    }


def autocorrelacao(retornos: np.ndarray, lag: int = 1) -> float:
    """Calcula autocorrelação de Pearson no lag especificado.

    Causal: usa apenas dados até o instante atual.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < lag + 2:
        return 0.0
    r0 = r[:-lag] if lag > 0 else r
    r1 = r[lag:] if lag > 0 else r
    if np.std(r0) == 0 or np.std(r1) == 0:
        return 0.0
    return float(np.corrcoef(r0, r1)[0, 1])


def acf(retornos: np.ndarray, max_lag: int = 20) -> list[float]:
    """Função de autocorrelação (ACF) para lags 1..max_lag."""
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    result = []
    for lag in range(1, max_lag + 1):
        result.append(autocorrelacao(r, lag))
    return result


def ljung_box(retornos: np.ndarray, lag: int = 10) -> dict[str, Any]:
    """Teste de Ljung-Box para autocorrelação.

    H0: os dados são independentes (sem autocorrelação).
    Retorna estatística Q, p-valor e conclusão.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < lag + 2:
        return {"estatistica": None, "p_valor": None, "autocorrelacionado": None, "erro": "amostra_insuficiente"}

    acf_vals = acf(r, lag)
    # Q = n*(n+2) * sum_{k=1}^{lag} rho_k^2 / (n-k)
    q = 0.0
    for k in range(1, lag + 1):
        rho = acf_vals[k - 1]
        q += (rho ** 2) / (n - k)
    q *= n * (n + 2)
    p = 1.0 - stats.chi2.cdf(q, df=lag)
    return {
        "estatistica": float(q),
        "p_valor": float(p),
        "autocorrelacionado": bool(p < 0.05),
    }


def variance_ratio(retornos: np.ndarray, k: int = 2) -> dict[str, Any]:
    """Variance Ratio Test (Lo & MacKinlay 1988).

    Testa se a série é um random walk.
    VR = Var(r_t + ... + r_{t+k-1}) / (k * Var(r_t)).
    VR > 1 sugere tendência (momentum).
    VR < 1 sugere reversão à média.

    Retorna VR, z-score assintótico e p-valor bilateral.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < k + 2:
        return {"vr": None, "z": None, "p_valor": None, "erro": "amostra_insuficiente"}

    # Variância dos retornos de 1 período
    var_1 = np.var(r, ddof=1)
    if var_1 <= 0:
        return {"vr": None, "z": None, "p_valor": None, "erro": "variancia_zero"}

    # Retornos agregados de k períodos
    r_k = np.array([np.sum(r[i:i + k]) for i in range(n - k + 1)])
    var_k = np.var(r_k, ddof=1)

    vr = var_k / (k * var_1)

    # z-score assintótico (homoscedástico)
    theta = (2 * (2 * k - 1) * (k - 1)) / (3 * k * (n + 1))
    z = (vr - 1.0) / math.sqrt(theta) if theta > 0 else 0.0
    p = 2 * (1 - stats.norm.cdf(abs(z)))

    return {
        "vr": float(vr),
        "z": float(z),
        "p_valor": float(p),
        "tendencia": bool(vr > 1.0 and p < 0.05),
        "reversao_media": bool(vr < 1.0 and p < 0.05),
    }


def adf_test(retornos: np.ndarray, max_lag: int = 10) -> dict[str, Any]:
    """Teste Augmented Dickey-Fuller (ADF) para raiz unitária.

    H0: a série tem raiz unitária (não estacionária).
    Implementação manual (sem statsmodels) usando regressão OLS.

    Retorna estatística ADF, p-valor aproximado e conclusão.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 20:
        return {"estatistica": None, "p_valor": None, "estacionaria": None, "erro": "amostra_insuficiente"}

    # Regressão: Δy_t = α + β*y_{t-1} + γ1*Δy_{t-1} + ... + γp*Δy_{t-p} + ε
    # Teste de H0: β = 0 (raiz unitária)
    # Usar lag baseado em AIC simplificado
    lag = min(max_lag, int(12 * (n / 100) ** (1.0 / 4.0)))
    lag = max(1, lag)

    # Diferenças
    dy = np.diff(r)
    y_lag = r[:-1]

    # Construir matriz de regressão
    # Δy_t = α + β*y_{t-1} + sum_{j=1}^{lag} γ_j * Δy_{t-j} + ε
    n_obs = len(dy) - lag
    if n_obs < 10:
        return {"estatistica": None, "p_valor": None, "estacionaria": None, "erro": "observacoes_insuficientes"}

    # Y = Δy_{lag+1:}
    Y = dy[lag:]
    # X: constante, y_{t-1}, Δy_{t-1}, ..., Δy_{t-lag}
    X = np.ones((n_obs, 2 + lag))
    X[:, 1] = y_lag[lag:]
    for j in range(1, lag + 1):
        X[:, 1 + j] = dy[lag - j: n_obs + lag - j]

    # OLS: β = (X'X)^-1 X'Y
    try:
        beta = np.linalg.lstsq(X, Y, rcond=None)[0]
    except np.linalg.LinAlgError:
        return {"estatistica": None, "p_valor": None, "estacionaria": None, "erro": "singularidade"}

    # Resíduos e erro padrão
    resid = Y - X @ beta
    sigma2 = np.sum(resid ** 2) / (n_obs - X.shape[1])
    var_beta = sigma2 * np.linalg.inv(X.T @ X)
    se_beta = math.sqrt(var_beta[1, 1]) if var_beta[1, 1] > 0 else 1e-10
    t_stat = beta[1] / se_beta

    # p-valor aproximado (MacKinnon, 1994) — simplificado via distribuição t
    # Usar valores críticos aproximados: para n grande, t ~ N(0,1)
    p = 2 * (1 - stats.norm.cdf(abs(t_stat)))

    return {
        "estatistica": float(t_stat),
        "p_valor": float(p),
        "estacionaria": bool(p < 0.05),
        "lag": lag,
    }


def hurst_exponent(retornos: np.ndarray, max_lag: int = 20) -> float:
    """Calcula o expoente de Hurst via R/S (rescaled range) analysis.

    H < 0.5: reversão à média (anti-persistente).
    H = 0.5: random walk.
    H > 0.5: tendência (persistente).

    Implementação simplificada com múltiplas janelas.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 20:
        return 0.5

    # Usar lags de 2 a max_lag
    lags = range(2, min(max_lag + 1, n // 2))
    rs_values = []
    for lag in lags:
        # Dividir série em blocos de tamanho lag
        n_blocks = n // lag
        if n_blocks < 1:
            continue
        rs_block = []
        for b in range(n_blocks):
            bloco = r[b * lag:(b + 1) * lag]
            mean_bloco = np.mean(bloco)
            desvios = np.cumsum(bloco - mean_bloco)
            R = np.max(desvios) - np.min(desvios)
            S = np.std(bloco, ddof=1)
            if S > 0:
                rs_block.append(R / S)
        if rs_block:
            rs_values.append((lag, np.mean(rs_block)))

    if len(rs_values) < 2:
        return 0.5

    # Regressão log-log: log(R/S) = H * log(lag) + c
    log_lags = np.log([x[0] for x in rs_values])
    log_rs = np.log([x[1] for x in rs_values if x[1] > 0])
    if len(log_rs) < 2:
        return 0.5

    # Ajuste linear
    A = np.vstack([log_lags[:len(log_rs)], np.ones(len(log_rs))]).T
    try:
        beta = np.linalg.lstsq(A, log_rs, rcond=None)[0]
    except np.linalg.LinAlgError:
        return 0.5
    return float(beta[0])


def hurst_exponent_preciso(retornos: np.ndarray, max_lag: int = 100) -> float:
    """Hurst via R/S sobre a série integrada (proxy de preço).

    O estimador legado `hurst_exponent` aplica R/S a retornos, o que introduz
    viés positivo amostral (ruído branco ~0.76 em vez de 0.5). Este estimador
    integra os retornos antes do R/S, estimando o H do processo de preço,
    com lags maiores (até n/4, limitado a max_lag).
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 50:
        return 0.5
    precos = np.cumsum(r - np.mean(r))  # integrado (demeaned)
    lags = list(range(4, min(max_lag + 1, n // 4) + 1))
    if len(lags) < 3:
        return 0.5
    rs_values = []
    for lag in lags:
        n_blocks = n // lag
        if n_blocks < 4:
            continue
        rs_block = []
        for b in range(n_blocks):
            bloco = precos[b * lag:(b + 1) * lag]
            desvios = np.cumsum(bloco - np.mean(bloco))
            R = np.max(desvios) - np.min(desvios)
            S = np.std(bloco, ddof=1)
            if S > 0:
                rs_block.append(R / S)
        if rs_block:
            rs_values.append((lag, float(np.mean(rs_block))))
    if len(rs_values) < 3:
        return 0.5
    log_lags = np.log([x[0] for x in rs_values])
    log_rs = np.log([x[1] for x in rs_values if x[1] > 0])
    if len(log_rs) < 3:
        return 0.5
    A = np.vstack([log_lags[:len(log_rs)], np.ones(len(log_rs))]).T
    try:
        beta = np.linalg.lstsq(A, log_rs, rcond=None)[0]
    except np.linalg.LinAlgError:
        return 0.5
    return float(beta[0])


def hurst_exponent_agregado(retornos: np.ndarray, max_lag: int = 256) -> float:
    """Hurst por variância agregada (Thurner/Schmitt).

    sigma(k) = desvio dos somados de k retornos; para um caminho aleatório
    sigma(k) ~ k^H (H=0.5). Estimador menos viciado que R/S em retornos.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 100:
        return 0.5
    # séries de somas cumulativas (proxy de preço) para somar janelas
    precos = np.cumsum(r)
    maximo = min(max_lag, n // 4)
    lags = [k for k in (2, 4, 8, 16, 32, 64, 128, 256) if k <= maximo]
    if len(lags) < 3:
        return 0.5
    sigmas = []
    for k in lags:
        somas = precos[k:] - precos[:-k]
        s = float(np.std(somas, ddof=1))
        if s > 0:
            sigmas.append((k, s))
    if len(sigmas) < 3:
        return 0.5
    log_k = np.log([x[0] for x in sigmas])
    log_s = np.log([x[1] for x in sigmas])
    A = np.vstack([log_k, np.ones(len(log_k))]).T
    try:
        beta = np.linalg.lstsq(A, log_s, rcond=None)[0]
    except np.linalg.LinAlgError:
        return 0.5
    return float(beta[0])


def dfa(retornos: np.ndarray, max_scale: int = 20) -> float:
    """Detrended Fluctuation Analysis (DFA).

    Retorna o expoente de escala α.
    α < 0.5: anti-persistente (reversão à média).
    α = 0.5: random walk.
    α > 0.5: persistente (tendência).

    Implementação simplificada.
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r)
    if n < 20:
        return 0.5

    # Profile: Y(k) = sum_{i=1}^{k} (r_i - mean(r))
    profile = np.cumsum(r - np.mean(r))

    scales = range(4, min(max_scale + 1, n // 4))
    fluctuations = []
    for scale in scales:
        n_segments = n // scale
        if n_segments < 2:
            continue
        f_values = []
        for seg in range(n_segments):
            seg_data = profile[seg * scale:(seg + 1) * scale]
            x = np.arange(len(seg_data))
            # Regressão linear (detrending)
            A = np.vstack([x, np.ones(len(x))]).T
            try:
                beta = np.linalg.lstsq(A, seg_data, rcond=None)[0]
                trend = A @ beta
                resid = seg_data - trend
                f_values.append(np.sqrt(np.mean(resid ** 2)))
            except np.linalg.LinAlgError:
                continue
        if f_values:
            fluctuations.append((scale, np.mean(f_values)))

    if len(fluctuations) < 2:
        return 0.5

    log_scales = np.log([x[0] for x in fluctuations])
    log_f = np.log([x[1] for x in fluctuations if x[1] > 0])
    if len(log_f) < 2:
        return 0.5

    A = np.vstack([log_scales[:len(log_f)], np.ones(len(log_f))]).T
    try:
        beta = np.linalg.lstsq(A, log_f, rcond=None)[0]
    except np.linalg.LinAlgError:
        return 0.5
    return float(beta[0])


def volatilidade_realizada(retornos: np.ndarray, janela: int = 20) -> np.ndarray:
    """Calcula volatilidade realizada (desvio padrão móvel) causal.

    Usa janela móvel de tamanho `janela` sobre retornos passados.
    """
    r = np.asarray(retornos, dtype=float)
    n = len(r)
    if n < janela:
        return np.array([])
    vol = np.array([np.std(r[i:i + janela], ddof=1) for i in range(n - janela + 1)])
    return vol


def volatilidade_parkinson(high: np.ndarray, low: np.ndarray) -> np.ndarray:
    """Volatilidade de Parkinson (usa high/low).

    σ² = (1/(4*ln(2))) * (ln(H/L))²
    """
    h = np.asarray(high, dtype=float)
    l = np.asarray(low, dtype=float)
    if len(h) != len(l) or len(h) == 0:
        return np.array([])
    ratio = np.log(h / l)
    return np.sqrt(np.mean(ratio ** 2) / (4 * math.log(2)))


def volatilidade_garman_klass(
    open_: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray
) -> np.ndarray:
    """Volatilidade de Garman-Klass (usa OHLC).

    σ² = 0.5*(ln(H/L))² - (2*ln(2)-1)*(ln(C/O))²
    """
    o = np.asarray(open_, dtype=float)
    h = np.asarray(high, dtype=float)
    l = np.asarray(low, dtype=float)
    c = np.asarray(close, dtype=float)
    if not (len(o) == len(h) == len(l) == len(c)):
        return np.array([])
    hl = np.log(h / l)
    co = np.log(c / o)
    var = 0.5 * hl ** 2 - (2 * math.log(2) - 1) * co ** 2
    return np.sqrt(np.mean(var))


def sharpe_ratio(retornos: np.ndarray, rf: float = 0.0) -> float:
    """Calcula Sharpe ratio (retorno médio / desvio padrão)."""
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return 0.0
    excess = r - rf
    std = np.std(excess, ddof=1)
    if std <= 0:
        return 0.0
    return float(np.mean(excess) / std)


def max_drawdown(equity: np.ndarray) -> float:
    """Calcula Maximum Drawdown (MDD) de uma série de equity."""
    eq = np.asarray(equity, dtype=float)
    if len(eq) == 0:
        return 0.0
    peak = np.maximum.accumulate(eq)
    dd = (eq - peak) / np.where(peak > 0, peak, 1.0)
    return float(np.min(dd))


def resumo_estatistico_completo(retornos: np.ndarray) -> dict[str, Any]:
    """Executa análise estatística completa sobre uma série de retornos.

    Retorna dicionário com:
    - estatísticas descritivas
    - teste de normalidade (Jarque-Bera, Shapiro-Wilk)
    - autocorrelação (ACF lags 1-10)
    - Ljung-Box
    - Variance Ratio (k=2, 5, 10)
    - ADF (estacionariedade)
    - Hurst exponent
    - DFA
    - Sharpe ratio
    """
    r = np.asarray(retornos, dtype=float)
    r = r[np.isfinite(r)]

    resultado: dict[str, Any] = {}
    resultado["descritivas"] = estatisticas_descritivas(r)
    resultado["normalidade_jb"] = teste_normalidade_jarque_bera(r)
    resultado["normalidade_shapiro"] = teste_normalidade_shapiro(r)
    resultado["acf"] = acf(r, max_lag=10)
    resultado["ljung_box"] = ljung_box(r, lag=10)
    resultado["variance_ratio_k2"] = variance_ratio(r, k=2)
    resultado["variance_ratio_k5"] = variance_ratio(r, k=5)
    resultado["variance_ratio_k10"] = variance_ratio(r, k=10)
    resultado["adf"] = adf_test(r)
    resultado["hurst"] = hurst_exponent(r)
    resultado["dfa"] = dfa(r)
    resultado["sharpe"] = sharpe_ratio(r)
    return resultado
