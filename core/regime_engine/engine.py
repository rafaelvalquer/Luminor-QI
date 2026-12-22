"""Market Regime Engine (P4/A5).

Classificação causal de regimes: tendência, volatilidade e lateral.
Sem acesso a observações futuras e sem normalização global.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass
class Regime:
    """Classificação de regime em um ponto da série."""

    data: Any
    tendencia: str
    volatilidade: str
    confianca: float
    metodo: str = "zscore_sma_causal"


def _zscore(serie: np.ndarray) -> np.ndarray:
    """Z-score usando apenas a janela passada (causal)."""
    if len(serie) == 0:
        return np.array([], dtype=float)
    media = np.cumsum(serie) / np.arange(1, len(serie) + 1)
    var = np.cumsum(serie**2) / np.arange(1, len(serie) + 1) - media**2
    desvio = np.sqrt(np.maximum(var, 0))
    return np.divide(serie - media, desvio, out=np.zeros_like(serie), where=desvio > 0)  # type: ignore[no-any-return]


def _sma(values: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(values, np.nan, dtype=float)
    if window <= 0 or window > len(values):
        return out
    cum = np.cumsum(values)
    out[window - 1 :] = (cum[window - 1 :] - np.concatenate([[0], cum[:-window]])) / window
    return out


def classificar_regime(
    fechamentos: list[float] | np.ndarray,
    vol_window: int = 20,
    tendencia_window: int = 50,
    z_vol_limite: float = 1.0,
) -> list[Regime]:
    """Classifica cada candle de forma causal.

    - Tendência: compara preço atual com SMA de `tendencia_window`.
    - Volatilidade: z-score da volatilidade realizada na janela.
    Sem look-ahead bias: usa apenas dados até o índice atual.
    """
    precos = np.asarray(fechamentos, dtype=float)
    if len(precos) == 0:
        return []
    if vol_window <= 0 or vol_window > len(precos):
        vol_window = max(1, len(precos) // 2)
    if tendencia_window <= 0 or tendencia_window > len(precos):
        tendencia_window = max(1, len(precos))

    returns = np.diff(precos, prepend=precos[0])
    vol = np.sqrt(np.convolve(returns**2, np.ones(vol_window) / vol_window, mode="full"))[
        : len(precos)
    ]
    z = _zscore(vol)
    sma = _sma(precos, tendencia_window)
    resultados: list[Regime] = []
    for i in range(len(precos)):
        preco_atual = precos[i]
        if np.isnan(sma[i]):
            tendencia = "indeterminado"
        elif preco_atual > sma[i]:
            tendencia = "alta"
        elif preco_atual < sma[i]:
            tendencia = "baixa"
        else:
            tendencia = "lateral"
        zv = z[i] if not np.isnan(z[i]) else 0.0
        volatilidade = "alta_volatilidade" if zv >= z_vol_limite else "baixa_volatilidade"
        confianca = float(np.clip(0.5 + 0.5 * abs(zv), 0.5, 1.0))
        resultados.append(
            Regime(
                data=None,
                tendencia=tendencia,
                volatilidade=volatilidade,
                confianca=confianca,
            )
        )
    return resultados


__all__ = ["Regime", "classificar_regime"]
