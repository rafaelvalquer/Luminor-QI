"""Estratégias quantitativas causais (V5) sobre o motor de execução compartilhado.

Cada estratégia é `sinal(precos, i, **params) -> int` CAUSAL (usa apenas preços
até i, inclusive), retornando 1 (compra), -1 (venda) ou 0 (neutro). O
MotorExecucao executa com defasagem t+1, custos reais, stops/alvos/gaps e
mark-to-market. Usa close como proxy OHLC quando não há OHLC (sinal por close).

Estratégias: SMA/EMA cross, RSI, Momentum, Reversão à média, Rompimento,
Bollinger, ADX, MACD, combinada.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from core.technical_engine.indicators import adx, atr, ema, macd, rsi, sma
from core.technical_engine.indicators import bollinger as _bollinger_ind


def _last(arr: np.ndarray) -> float | None:
    if arr is None or len(arr) == 0:
        return None
    v = float(arr[-1])
    return v if math.isfinite(v) else None


def _sma_series(precos: Sequence[float], window: int) -> np.ndarray | None:
    if len(precos) < window:
        return None
    return sma(np.asarray(precos, dtype=float), window=window)


# --- Estratégias (causais, ate i) ---
def sma_cross(precos: Sequence[float], i: int, fast: int = 10, slow: int = 30) -> int:
    if i < slow:
        return 0
    janela = precos[: i + 1]
    f_arr = _sma_series(janela, fast)
    s_arr = _sma_series(janela, slow)
    f = _last(f_arr) if f_arr is not None else None
    s = _last(s_arr) if s_arr is not None else None
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def ema_cross(precos: Sequence[float], i: int, fast: int = 12, slow: int = 26) -> int:
    if i < slow:
        return 0
    f = _last(ema(np.asarray(precos[: i + 1], dtype=float), window=fast))
    s = _last(ema(np.asarray(precos[: i + 1], dtype=float), window=slow))
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def rsi_strategy(precos: Sequence[float], i: int, window: int = 14, sobrelustro: float = 70.0,
                 subvendido: float = 30.0) -> int:
    if i < window:
        return 0
    r = _last(rsi(np.asarray(precos[: i + 1], dtype=float), window=window))
    if r is None:
        return 0
    if r >= sobrelustro:
        return -1
    if r <= subvendido:
        return 1
    return 0


def momentum(precos: Sequence[float], i: int, window: int = 20) -> int:
    if i < window:
        return 0
    base = precos[i - window]
    if base <= 0:
        return 0
    return 1 if precos[i] > base else (-1 if precos[i] < base else 0)


def reversao_media(precos: Sequence[float], i: int, window: int = 20, z: float = 1.0) -> int:
    if i < window:
        return 0
    janela = precos[i - window + 1 : i + 1]
    media = sum(janela) / len(janela)
    var = sum((x - media) ** 2 for x in janela) / len(janela)
    desvio = math.sqrt(var)
    if desvio <= 0:
        return 0
    zscore = (precos[i] - media) / desvio
    if zscore < -z:
        return 1
    if zscore > z:
        return -1
    return 0


def breakout(precos: Sequence[float], i: int, window: int = 20, atr_mult: float = 2.0) -> int:
    if i < window:
        return 0
    anterior = precos[i - window : i]
    alto = max(anterior)
    baixo = min(anterior)
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        a = _last(atr(arr, arr, arr, window=14))
    except Exception:
        a = None
    limiar = atr_mult * (a if a is not None else 0.0)
    if precos[i] > alto + limiar:
        return 1
    if precos[i] < baixo - limiar:
        return -1
    return 0


def estrategia_bollinger(precos: Sequence[float], i: int, window: int = 20, n_std: float = 2.0) -> int:
    if i < window:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        medio, superior, inferior = _bollinger_ind(arr, arr, arr, window=window, num_std=n_std)
        mu, up, lo = _last(medio), _last(superior), _last(inferior)
    except Exception:
        return 0
    if mu is None or up is None or lo is None:
        return 0
    if precos[i] <= lo:
        return 1
    if precos[i] >= up:
        return -1
    return 0


def adx_strategy(precos: Sequence[float], i: int, window: int = 14, limiar: float = 25.0) -> int:
    if i < max(window, 26) + 2:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        a = _last(adx(arr, arr, arr, window=window))
    except Exception:
        return 0
    if a is None:
        return 0
    if a < limiar:
        return 0  # sem tendencia forte
    # direcao: EMA rapida vs lenta
    f = _last(ema(arr, window=12))
    s = _last(ema(arr, window=26))
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def macd_strategy(precos: Sequence[float], i: int, fast: int = 12, slow: int = 26,
                  sinal: int = 9) -> int:
    if i < slow + sinal:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        linha, sinal_lin, _hist = macd(arr, fast=fast, slow=slow, signal=sinal)
        linha_val, sinal_val = _last(linha), _last(sinal_lin)
    except Exception:
        return 0
    if linha_val is None or sinal_val is None:
        return 0
    if linha_val > sinal_val:
        return 1
    if linha_val < sinal_val:
        return -1
    return 0


def combinada(precos: Sequence[float], i: int, modo: str = "sma+rsi") -> int:
    """Combinacao simples: voto de SMA cross + RSI (ou MACD)."""
    if modo == "sma+rsi":
        a = sma_cross(precos, i, 10, 30)
        b = rsi_strategy(precos, i, 14, 70.0, 30.0)
    elif modo == "macd+rsi":
        a = macd_strategy(precos, i)
        b = rsi_strategy(precos, i, 14, 70.0, 30.0)
    else:
        return 0
    voto = a + b
    return 1 if voto > 0 else (-1 if voto < 0 else 0)


# Registro de estrategias
ESTRATEGIAS: dict[str, Callable[..., int]] = {
    "sma_cross": sma_cross,
    "ema_cross": ema_cross,
    "rsi": rsi_strategy,
    "momentum": momentum,
    "reversao_media": reversao_media,
    "breakout": breakout,
    "bollinger": estrategia_bollinger,
    "adx": adx_strategy,
    "macd": macd_strategy,
    "combinada": combinada,
}


def lista_estrategias() -> list[str]:
    return list(ESTRATEGIAS)


__all__ = [
    "sma_cross", "ema_cross", "rsi_strategy", "momentum", "reversao_media",
    "breakout", "estrategia_bollinger", "adx_strategy", "macd_strategy", "combinada",
    "ESTRATEGIAS", "lista_estrategias",
]
