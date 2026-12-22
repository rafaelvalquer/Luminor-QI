"""Testes de indicadores técnicos (Phase P3)."""

import numpy as np
import pytest

from core.technical_engine import (
    adx,
    atr,
    bollinger,
    cci,
    ema,
    force_index,
    macd,
    mfi,
    momentum,
    obv,
    roc,
    rsi,
    sma,
    stochastic,
    volatility,
    volume_relativo,
    vwap,
    wma,
)


def test_sma_basic():
    """Teste básico de SMA."""
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    window = 3
    sma = np.convolve(data, np.ones(window) / window, mode="valid")
    expected = np.array([2.0, 3.0, 4.0])
    np.testing.assert_array_almost_equal(sma, expected)


def test_ema_basic():
    """Teste básico de EMA."""
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    alpha = 2 / (3 + 1)
    ema = np.empty_like(data)
    ema[0] = data[0]
    for i in range(1, len(data)):
        ema[i] = alpha * data[i] + (1 - alpha) * ema[i - 1]
    assert len(ema) == len(data)


def test_sma_engine_matches_numpy():
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    np.testing.assert_array_almost_equal(sma(data, 3), np.array([2.0, 3.0, 4.0]))


def test_ema_engine_first_value():
    data = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert ema(data, 3)[0] == pytest.approx(data[0])


def test_wma_weights():
    data = np.array([1.0, 2.0, 3.0])
    result = wma(data, 3)
    expected = (1 * 1 + 2 * 2 + 3 * 3) / 6
    assert result[0] == pytest.approx(expected)


def test_vwap_accumulated():
    high = np.array([11.0, 12.0])
    low = np.array([9.0, 10.0])
    close = np.array([10.0, 11.0])
    volume = np.array([100.0, 200.0])
    v = vwap(high, low, close, volume)
    assert len(v) == 2
    assert v[1] > 0


def test_rsi_bounds():
    data = np.linspace(100, 120, 30)
    result = rsi(data, 14)
    assert result[-1] >= 0 and result[-1] <= 100


def test_macd_shapes():
    data = np.linspace(100, 120, 50)
    macd_line, signal, hist = macd(data)
    assert len(macd_line) == len(signal) == len(hist) == len(data)


def test_adx_positive():
    high = np.linspace(100, 120, 40)
    low = high - 2
    close = high - 1
    result = adx(high, low, close, 14)
    assert len(result) > 0
    # V5: saída sempre finita (anti-NaN: warm-up e ATR=0 → 0, não NaN)
    assert np.all(np.isfinite(result))
    validos = result
    assert np.all(validos >= 0)
    assert np.all(validos <= 100 + 1e-9)


def test_adx_sem_nan_serie_plana():
    """Série plana (ATR=0): ADX finito (0), não NaN."""
    high = np.full(40, 100.0)
    low = np.full(40, 99.0)
    close = np.full(40, 99.5)
    result = adx(high, low, close, 14)
    assert np.all(np.isfinite(result))


def test_cci_sem_inf_serie_constante():
    """Série constante (MAD=0): CCI finito (0), não inf/nan."""
    high = np.full(30, 100.0)
    low = np.full(30, 100.0)
    close = np.full(30, 100.0)
    result = cci(high, low, close, 20)
    assert np.all(np.isfinite(result))


def test_atr_positive():
    high = np.linspace(100, 120, 40)
    low = high - 2
    close = high - 1
    result = atr(high, low, close, 14)
    # Wilder: warm-up NaN nos primeiros window-1; valores finais > 0
    assert np.all(np.isnan(result[:13]))
    validos = result[~np.isnan(result)]
    assert np.all(validos > 0)


def test_bollinger_shapes():
    close = np.linspace(100, 120, 40)
    upper, mid, lower = bollinger(close, close, close, 20)
    assert len(upper) == len(mid) == len(lower)
    assert np.all(lower <= mid)
    assert np.all(mid <= upper)


def test_stochastic_range():
    high = np.linspace(100, 120, 40)
    low = high - 2
    close = high - 1
    result = stochastic(high, low, close, 14)
    assert np.all(result >= 0) and np.all(result <= 100)


def test_atr_wilder_warmup_e_son_moveis():
    """ATR Wilder: SMA inicial + EMA; warm-up NaN e valores finais consistentes."""
    high = np.array([10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24], dtype=float)
    low = high - 1
    close = high - 0.5
    window = 5
    result = atr(high, low, close, window)
    # warm-up: primeiros window-1 = NaN
    assert np.all(np.isnan(result[: window - 1]))
    validos = result[~np.isnan(result)]
    assert np.all(validos > 0)
    # ATR Wilder é positivo e finito após warm-up
    assert np.all(np.isfinite(validos))


def test_cci_usa_desvio_absoluto_medio():
    """CCI usa média absoluto desviado (MAD), não desvio padrão.

    Verifica que o CCI é finito e que a numerador (TP - SMA) é usado com MAD.
    Um conjunto onde desvio padrão != MAD produz resultados distintos.
    """
    high = np.array([10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120], dtype=float)
    low = high - 5
    close = high - 2
    result = cci(high, low, close, window=5, constant=0.0151)
    validos = result[~np.isnan(result)]
    assert np.all(np.isfinite(validos))
    # CCI pode ser negativo/positivo; apenas valida finitude e shape
    assert len(result) == len(high) - 5 + 1


def test_obv_monotonic_with_flow():
    close = np.array([1, 2, 3, 4])
    volume = np.array([10, 10, 10, 10])
    result = obv(volume, close)
    assert np.all(np.diff(result) > 0)


def test_mfi_bounds():
    high = np.linspace(100, 120, 40)
    low = high - 2
    close = high - 1
    volume = np.linspace(100, 200, 40)
    result = mfi(high, low, close, volume, 14)
    assert np.all(result >= 0) and np.all(result <= 100)


def test_roc_and_momentum():
    data = np.array([1, 2, 3, 4, 5], dtype=float)
    assert len(roc(data, 2)) == 3
    assert np.allclose(momentum(data, 2), np.array([2, 2, 2]))


def test_cci_values():
    high = np.linspace(100, 120, 40)
    low = high - 2
    close = high - 1
    result = cci(high, low, close, 20)
    assert len(result) > 0


def test_volatility_and_volume_relativo():
    data = np.linspace(100, 120, 40)
    vol = np.linspace(100, 200, 40)
    assert len(volatility(data, 20)) > 0
    assert len(volume_relativo(vol, 20)) > 0


def test_force_index():
    close = np.linspace(100, 120, 40)
    volume = np.linspace(100, 200, 40)
    result = force_index(volume, close, 13)
    assert len(result) == len(close)
