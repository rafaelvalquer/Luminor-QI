"""Indicadores técnicos (P3).

Implementações vetorizadas com NumPy, sem dependências externas.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray

Array1D = NDArray[np.float64]


def _validate(values: np.ndarray) -> Array1D:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1:
        raise ValueError("Valores devem ser um vetor 1D")
    return values


def sma(values: np.ndarray, window: int) -> np.ndarray:
    """Média móvel simples."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    return np.convolve(values, np.ones(window) / window, mode="valid")


def ema(values: np.ndarray, window: int) -> np.ndarray:
    """Média móvel exponencial."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    alpha = 2 / (window + 1)
    result = np.empty_like(values)
    result[0] = values[0]
    for i in range(1, len(values)):
        result[i] = alpha * values[i] + (1 - alpha) * result[i - 1]
    return result


def wma(values: np.ndarray, window: int) -> np.ndarray:
    """Média móvel ponderada."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    weights = np.arange(1, window + 1, dtype=float)
    weights /= weights.sum()
    return np.convolve(values, weights[::-1], mode="valid")


def vwap(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """Volume Weighted Average Price (VWAP) acumulado."""
    high, low, close, volume = (np.asarray(x, dtype=float) for x in (high, low, close, volume))
    typical = (high + low + close) / 3
    pv = typical * volume
    return np.cumsum(pv) / np.cumsum(volume)  # type: ignore[no-any-return]


def rsi(values: np.ndarray, window: int = 14) -> np.ndarray:
    """Relative Strength Index."""
    values = _validate(values)
    if window <= 0 or window >= len(values):
        raise ValueError("Janela inválida")
    deltas = np.diff(values)
    gain = np.where(deltas > 0, deltas, 0.0)
    loss = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = np.convolve(gain, np.ones(window) / window, mode="valid")
    avg_loss = np.convolve(loss, np.ones(window) / window, mode="valid")
    rs = np.divide(avg_gain, avg_loss, out=np.full_like(avg_gain, np.nan), where=avg_loss != 0)
    result = 100 - (100 / (1 + rs))
    result = np.where(avg_loss == 0, 100.0, result)
    result = np.where((avg_gain == 0) & (avg_loss == 0), 50.0, result)
    return result


def dema(values: np.ndarray, window: int) -> np.ndarray:
    """Double Exponential Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    e1 = ema(values, window)
    e2 = ema(e1, window)
    return 2 * e1 - e2


def tema(values: np.ndarray, window: int) -> np.ndarray:
    """Triple Exponential Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    e1 = ema(values, window)
    e2 = ema(e1, window)
    e3 = ema(e2, window)
    return 3 * e1 - 3 * e2 + e3


def hma(values: np.ndarray, window: int) -> np.ndarray:
    """Hull Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    half = max(1, window // 2)
    sqrt_w = max(1, int(np.sqrt(window)))
    wma_half = wma(values, half)
    wma_full = wma(values, window)
    # align lengths: wma_half is longer
    diff = len(wma_half) - len(wma_full)
    aligned = wma_half[diff:] - wma_full
    return wma(aligned, sqrt_w)


def rma(values: np.ndarray, window: int) -> np.ndarray:
    """Wilder's Moving Average (RMA)."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    result = np.full_like(values, np.nan)
    result[window - 1] = np.mean(values[:window])
    alpha = 1.0 / window
    for i in range(window, len(values)):
        result[i] = result[i - 1] + alpha * (values[i] - result[i - 1])
    return result


def zlema(values: np.ndarray, window: int) -> np.ndarray:
    """Zero Lag Exponential Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    lag = (window - 1) // 2
    adjusted = values.copy()
    adjusted[lag:] = values[lag:] + (values[lag:] - values[:-lag] if lag > 0 else 0)
    if lag > 0:
        adjusted[lag:] = values[lag:] + (values[lag:] - values[:-lag])
    return ema(adjusted, window)


def alma(values: np.ndarray, window: int, offset: float = 0.85, sigma: float = 6.0) -> np.ndarray:
    """Arnaud Legoux Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    m = offset * (window - 1)
    s = window / sigma
    weights = np.exp(-((np.arange(window) - m) ** 2) / (2 * s * s))
    weights /= weights.sum()
    return np.convolve(values, weights[::-1], mode="valid")


def kama(values: np.ndarray, window: int = 10, fast: int = 2, slow: int = 30) -> np.ndarray:
    """Kaufman Adaptive Moving Average."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    n = len(values)
    result = np.full(n, np.nan)
    result[window - 1] = np.mean(values[:window])
    fast_sc = 2.0 / (fast + 1)
    slow_sc = 2.0 / (slow + 1)
    for i in range(window, n):
        change = abs(values[i] - values[i - window])
        volatility = np.sum(np.abs(np.diff(values[i - window + 1:i + 1])))
        er = change / volatility if volatility > 0 else 0.0
        sc = (er * (fast_sc - slow_sc) + slow_sc) ** 2
        result[i] = result[i - 1] + sc * (values[i] - result[i - 1])
    return result


def vwma(values: np.ndarray, volume: np.ndarray, window: int) -> np.ndarray:
    """Volume Weighted Moving Average."""
    values = _validate(values)
    volume = _validate(volume)
    if window <= 0 or window > len(values) or len(values) != len(volume):
        raise ValueError("Janela ou volume inválido")
    pv = values * volume
    pv_sum = np.convolve(pv, np.ones(window), mode="valid")
    vol_sum = np.convolve(volume, np.ones(window), mode="valid")
    return np.divide(pv_sum, vol_sum, out=np.full_like(pv_sum, np.nan), where=vol_sum != 0)


def median_ma(values: np.ndarray, window: int) -> np.ndarray:
    """Moving median."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    result = np.empty(len(values) - window + 1)
    for i in range(len(result)):
        result[i] = np.median(values[i:i + window])
    return result


def robust_ma(values: np.ndarray, window: int) -> np.ndarray:
    """Moving median (robust to outliers). Alias for median_ma."""
    return median_ma(values, window)


def trimmed_ma(values: np.ndarray, window: int, trim: float = 0.1) -> np.ndarray:
    """Trimmed moving average (remove outliers from both ends)."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    if trim < 0 or trim >= 0.5:
        raise ValueError("trim deve estar em [0, 0.5)")
    n_trim = int(window * trim)
    result = np.empty(len(values) - window + 1)
    for i in range(len(result)):
        w = np.sort(values[i:i + window])
        if n_trim > 0 and n_trim < len(w) // 2:
            w = w[n_trim:-n_trim]
        result[i] = np.mean(w)
    return result


def adaptive_vol_ma(values: np.ndarray, window: int = 20, vol_window: int = 10) -> np.ndarray:
    """Volatility-adaptive moving average: alpha adjusts based on recent volatility."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    result = np.full(len(values), np.nan)
    result[window - 1] = np.mean(values[:window])
    for i in range(window, len(values)):
        recent_vol = np.std(values[max(0, i - vol_window):i + 1])
        long_vol = np.std(values[max(0, i - window):i + 1])
        ratio = recent_vol / long_vol if long_vol > 0 else 1.0
        alpha = min(1.0, max(0.01, 2.0 / (window + 1) * ratio))
        result[i] = alpha * values[i] + (1 - alpha) * result[i - 1]
    return result
    """Trimmed moving average (remove outliers)."""
    values = _validate(values)
    if window <= 0 or window > len(values):
        raise ValueError("Janela inválida")
    if trim < 0 or trim >= 0.5:
        raise ValueError("trim deve estar em [0, 0.5)")
    n_trim = int(window * trim)
    result = np.empty(len(values) - window + 1)
    for i in range(len(result)):
        w = np.sort(values[i:i + window])
        if n_trim > 0:
            w = w[n_trim:-n_trim] if n_trim < len(w) // 2 else w
        result[i] = np.mean(w)
    return result
    """Relative Strength Index."""
    values = _validate(values)
    if window <= 0 or window >= len(values):
        raise ValueError("Janela inválida")
    deltas = np.diff(values)
    gain = np.where(deltas > 0, deltas, 0.0)
    loss = np.where(deltas < 0, -deltas, 0.0)
    avg_gain = np.convolve(gain, np.ones(window) / window, mode="valid")
    avg_loss = np.convolve(loss, np.ones(window) / window, mode="valid")
    rs = np.divide(avg_gain, avg_loss, out=np.full_like(avg_gain, np.nan), where=avg_loss != 0)
    result = 100 - (100 / (1 + rs))
    result = np.where(avg_loss == 0, 100.0, result)
    result = np.where((avg_gain == 0) & (avg_loss == 0), 50.0, result)
    return result


def macd(
    values: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calcula o Moving Average Convergence Divergence (MACD)."""
    values = _validate(values)
    if slow <= fast or signal <= 0:
        raise ValueError("Parâmetros MACD inválidos")
    fast_ema = ema(values, fast)
    slow_ema = ema(values, slow)
    macd_line = fast_ema - slow_ema
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def _wilder_suavizar(valores: np.ndarray, window: int) -> np.ndarray:
    """Suavização de Wilder (SMA inicial + EMA com alpha=1/window).

    Implementa a suavização usada por ATR/ADX/MFI (Wilder). Retorna array
    do mesmo tamanho, com NaN nos primeiros (window-1) valores.
    """
    valores = np.asarray(valores, dtype=float)
    n = len(valores)
    out = np.full(n, np.nan, dtype=float)
    if n < window or window <= 0:
        return out
    # SMA inicial nos primeiros `window` valores (índice window-1)
    out[window - 1] = float(np.mean(valores[:window]))
    # EMA a partir do índice window, alpha = 1/window
    alpha = 1.0 / window
    for i in range(window, n):
        out[i] = out[i - 1] + alpha * (valores[i] - out[i - 1])
    return out


def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 14) -> np.ndarray:
    """Average Directional Index (ADX) com suavização de Wilder.

    Implementa DM, TR, ATR (Wilder), DI+ / DI- (Wilder), DX e ADX (Wilder),
    conforme a especificação clássica.
    """
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    if len(high) <= window:
        raise ValueError("Serie curta demais para ADX")
    up = high[1:] - high[:-1]
    down = low[:-1] - low[1:]
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    tr = np.maximum(
        high[1:] - low[1:], np.maximum(np.abs(high[1:] - close[:-1]), np.abs(low[1:] - close[:-1]))
    )
    # Suavização de Wilder (inclui o primeiro TR/DM na janela)
    atr_w = _wilder_suavizar(tr, window)
    pdm_w = _wilder_suavizar(plus_dm, window)
    mdm_w = _wilder_suavizar(minus_dm, window)
    # DI+ / DI- (Wilder)
    with np.errstate(divide="ignore", invalid="ignore"):
        plus_di = 100 * pdm_w / atr_w
        minus_di = 100 * mdm_w / atr_w
    # DX (Wilder)
    with np.errstate(divide="ignore", invalid="ignore"):
        dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-12)
    # Anti-NaN: quando não há variação (ATR=0 ou DI+ = DI- = 0), DX = 0
    # (não há direção definida); evita propagar NaN no ADX.
    dx = np.where(np.isfinite(dx), dx, 0.0)
    # ADX = Wilder suavizado do DX
    adx_vals = _wilder_suavizar(dx, window)
    # Garante saída finita (Wilder pode gerar NaN nas primeiras janelas)
    adx_vals = np.where(np.isfinite(adx_vals), adx_vals, 0.0)
    return adx_vals


def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 14) -> np.ndarray:
    """Average True Range (ATR) com suavização de Wilder (SMA inicial + EMA)."""
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    tr = np.maximum(
        high[1:] - low[1:], np.maximum(np.abs(high[1:] - close[:-1]), np.abs(low[1:] - close[:-1]))
    )
    if window <= 0 or window > len(tr):
        raise ValueError("Janela inválida")
    # ATR Wilder: retorna alinhado a `tr` (tamanho len(tr)-? ) — usa suavização Wilder
    # _wilder_suavizar retorna NaN nos primeiros window-1; alinhamos ao início de tr.
    suav = _wilder_suavizar(tr, window)
    return suav


def bollinger(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 20, num_std: float = 2.0
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Bollinger Bands (superior, central, inferior)."""
    close = _validate(close)
    ma = sma(close, window)
    std = np.array([np.std(close[i : i + window], ddof=0) for i in range(len(close) - window + 1)])
    upper = ma + num_std * std
    lower = ma - num_std * std
    return upper, ma, lower


def stochastic(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 14
) -> np.ndarray:
    """Estocástico %K."""
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    if window <= 0 or window > len(close):
        raise ValueError("Janela inválida")
    highest = np.array([np.max(high[i : i + window]) for i in range(len(close) - window + 1)])
    lowest = np.array([np.min(low[i : i + window]) for i in range(len(close) - window + 1)])
    return 100 * (close[window - 1 :] - lowest) / (highest - lowest + 1e-12)  # type: ignore[no-any-return]


def obv(volume: np.ndarray, close: np.ndarray) -> np.ndarray:
    """On-Balance Volume."""
    volume, close = np.asarray(volume, dtype=float), np.asarray(close, dtype=float)
    delta = np.sign(np.diff(close))
    delta = np.concatenate([[0], delta])
    return np.cumsum(volume * delta)


def mfi(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray, window: int = 14
) -> np.ndarray:
    """Money Flow Index."""
    high, low, close, volume = (np.asarray(x, dtype=float) for x in (high, low, close, volume))
    typical = (high + low + close) / 3
    mf = typical * volume
    pos = np.where(typical[1:] >= typical[:-1], mf[1:], 0.0)
    neg = np.where(typical[1:] < typical[:-1], mf[1:], 0.0)
    if window <= 0 or window >= len(mf):
        raise ValueError("Janela inválida")
    pos_sum = np.convolve(pos, np.ones(window), mode="valid")
    neg_sum = np.convolve(neg, np.ones(window), mode="valid")
    mr = np.divide(pos_sum, neg_sum, out=np.full_like(pos_sum, np.nan), where=neg_sum != 0)
    result = 100 - (100 / (1 + mr))
    result = np.where(neg_sum == 0, 100.0, result)
    result = np.where((pos_sum == 0) & (neg_sum == 0), 50.0, result)
    return result


def roc(values: np.ndarray, window: int = 12) -> np.ndarray:
    """Rate of Change."""
    values = _validate(values)
    if window <= 0 or window >= len(values):
        raise ValueError("Janela inválida")
    return (values[window:] / values[:-window] - 1) * 100


def cci(
    high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 20, constant: float = 0.0151
) -> np.ndarray:
    """Commodity Channel Index (CCI) com desvio absoluto médio (MAD).

    CCI = (TP - SMA(TP, window)) / (constant * mean(|TP - SMA(TP, window)|))

    Usa MÉDIA ABSOLUTO DESVIADO (não desvio padrão), conforme a especificação
    clássica, com constante convencional 0.0151.
    """
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    typical = (high + low + close) / 3
    ma = sma(typical, window)
    # Desvio absoluto médio (MAD) ao longo da janela, alinhado à saída de SMA
    mad = np.array(
        [
            np.mean(np.abs(typical[i : i + window] - np.mean(typical[i : i + window])))
            for i in range(len(typical) - window + 1)
        ]
    )
    numerador = typical[window - 1 :] - ma
    # Anti-NaN/infinito: quando MAD=0 (preço constante), CCI é indefinido; usa 0
    with np.errstate(divide="ignore", invalid="ignore"):
        cci_vals = numerador / (constant * mad + 1e-12)
    cci_vals = np.where(np.isfinite(cci_vals), cci_vals, 0.0)
    return cci_vals


def momentum(values: np.ndarray, window: int = 10) -> np.ndarray:
    """Momentum simples."""
    values = _validate(values)
    if window <= 0 or window >= len(values):
        raise ValueError("Janela inválida")
    return values[window:] - values[:-window]


def volatility(values: np.ndarray, window: int = 20) -> np.ndarray:
    """Desvio padrão logarítmico de retornos (volatilidade histórica)."""
    values = _validate(values)
    returns = np.log(values[1:] / values[:-1])
    if window <= 0 or window > len(returns):
        raise ValueError("Janela inválida")
    return np.array(
        [np.std(returns[i : i + window], ddof=0) for i in range(len(returns) - window + 1)]
    )


def volume_relativo(volume: np.ndarray, window: int = 20) -> np.ndarray:
    """Volume relativo (volume / média móvel)."""
    volume = np.asarray(volume, dtype=float)
    ma = np.convolve(volume, np.ones(window) / window, mode="valid")
    return volume[window - 1 :] / (ma + 1e-12)  # type: ignore[no-any-return]


def force_index(volume: np.ndarray, close: np.ndarray, window: int = 13) -> np.ndarray:
    """Force Index."""
    volume, close = np.asarray(volume, dtype=float), np.asarray(close, dtype=float)
    fi = volume * (close - np.roll(close, 1))
    fi[0] = 0
    return ema(fi, window)


__all__ = [
    "sma",
    "ema",
    "wma",
    "vwap",
    "rsi",
    "macd",
    "adx",
    "atr",
    "bollinger",
    "stochastic",
    "obv",
    "mfi",
    "roc",
    "cci",
    "momentum",
    "volatility",
    "volume_relativo",
    "force_index",
]
