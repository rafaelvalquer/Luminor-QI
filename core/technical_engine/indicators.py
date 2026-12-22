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


def adx(high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 14) -> np.ndarray:
    """Average Directional Index (ADX)."""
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
    atr = np.convolve(tr, np.ones(window) / window, mode="valid")
    plus_di = 100 * np.convolve(plus_dm, np.ones(window) / window, mode="valid") / atr
    minus_di = 100 * np.convolve(minus_dm, np.ones(window) / window, mode="valid") / atr
    dx = 100 * np.abs(plus_di - minus_di) / (plus_di + minus_di + 1e-12)
    return np.convolve(dx, np.ones(window) / window, mode="valid")


def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, window: int = 14) -> np.ndarray:
    """Average True Range (ATR)."""
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    tr = np.maximum(
        high[1:] - low[1:], np.maximum(np.abs(high[1:] - close[:-1]), np.abs(low[1:] - close[:-1]))
    )
    if window <= 0 or window > len(tr):
        raise ValueError("Janela inválida")
    return np.convolve(tr, np.ones(window) / window, mode="valid")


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
    """Commodity Channel Index."""
    high, low, close = (np.asarray(x, dtype=float) for x in (high, low, close))
    typical = (high + low + close) / 3
    ma = sma(typical, window)
    de = np.array([np.std(typical[i : i + window]) for i in range(len(typical) - window + 1)])
    return (typical[window - 1 :] - ma) / (constant * de)  # type: ignore[no-any-return]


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
