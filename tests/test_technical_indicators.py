"""Testes de indicadores técnicos (Phase P3)."""

import numpy as np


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
