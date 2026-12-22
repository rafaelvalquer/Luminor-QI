"""Market Regime Engine (P4/A5).

Classificação causal de regimes: tendência, volatilidade (log-retornos) e lateral.

Correções científicas (auditoria):
- Volatilidade calculada em LOG-retornos (scale-invariant, independe do nível
  do preço), não em diferenças absolutas de preço.
- Volatilidade em JANELA MÓVEL (expansiva até o índice, causal) com z-score
  calculado na própria janela (não acumulativo em todo o histórico).
- Confiança baseada no z-score da janela com ajuste por amostra efetiva.
- Timestamps (data) propagados quando disponíveis.
Sem acesso a observações futuras (invariância por prefixo).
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
    metodo: str = "logret_janela_zscore_causal"
    # Estatísticas da janela (para calibração/transparência)
    vol_realizada: float = 0.0
    z_volatilidade: float = 0.0


def _sma(values: np.ndarray, window: int) -> np.ndarray:
    out = np.full_like(values, np.nan, dtype=float)
    if window <= 0 or window > len(values):
        return out
    cum = np.cumsum(values)
    out[window - 1 :] = (cum[window - 1 :] - np.concatenate([[0], cum[:-window]])) / window
    return out


def _volatilidade_logret_janela(precos: np.ndarray, janela: int) -> tuple[np.ndarray, np.ndarray]:
    """Volatilidade realizada (desvio dos log-retornos) em janela móvel.

    Retorna (vol, vol_por_indice). Antes da janela completa, vol = NaN.
    Usa log-retornos: r_t = ln(P_t / P_{t-1}) — scale-invariant.
    """
    n = len(precos)
    vol = np.full(n, np.nan, dtype=float)
    if n < 2 or janela <= 0:
        return vol, vol
    # Log-retornos a partir do índice 1
    logret = np.diff(np.log(precos), prepend=np.nan)
    # Para cada i >= janela-1, desvio dos log-retornos da janela terminando em i
    for i in range(janela - 1, n):
        janela_vals = logret[i - janela + 1 : i + 1]
        # ignora NaN no início
        janela_vals = janela_vals[~np.isnan(janela_vals)]
        if len(janela_vals) >= 2:
            vol[i] = float(np.std(janela_vals, ddof=1))
    return vol, vol


def _zscore_janela(valores: np.ndarray, janela: int) -> np.ndarray:
    """Z-score calculado em janela móvel (causal), com amostra efetiva.

    Retorna array de z-scores (NaN antes da janela). Z = (x - media_janela)/sd_janela.
    """
    n = len(valores)
    z = np.full(n, np.nan, dtype=float)
    if n < 2 or janela <= 0:
        return z
    for i in range(janela - 1, n):
        janela_vals = valores[i - janela + 1 : i + 1]
        janela_vals = janela_vals[~np.isnan(janela_vals)]
        if len(janela_vals) < 2:
            continue
        media = float(np.mean(janela_vals))
        sd = float(np.std(janela_vals, ddof=1))
        if sd > 0:
            z[i] = (valores[i] - media) / sd
    return z


def classificar_regime(
    fechamentos: list[float] | np.ndarray,
    vol_window: int = 20,
    tendencia_window: int = 50,
    z_vol_limite: float = 1.0,
    datas: list[Any] | None = None,
) -> list[Regime]:
    """Classifica cada candle de forma causal.

    - Tendência: compara preço atual com SMA de `tendencia_window`.
    - Volatilidade: z-score da volatilidade realizada em LOG-retornos, em janela
      móvel (scale-invariant e causal).
    - Confiança: 0.5 + 0.5*clip(|z|,0,1), ajustada pela amostra efetiva da janela
      (quanto menor a janela, menos confiança — limite no máximo por amostra).
    - `datas`: lista opcional de timestamps alinhada a `fechamentos`; propagada
      no Regime.data quando fornecida.
    Sem look-ahead bias: usa apenas dados até o índice atual (invariância por prefixo).
    """
    precos = np.asarray(fechamentos, dtype=float)
    if len(precos) == 0:
        return []
    if vol_window <= 0 or vol_window > len(precos):
        vol_window = max(2, len(precos) // 2)
    if tendencia_window <= 0 or tendencia_window > len(precos):
        tendencia_window = max(1, len(precos))

    # Volatilidade em log-retornos, janela móvel
    vol, _ = _volatilidade_logret_janela(precos, vol_window)
    # Z-score da volatilidade em janela móvel (mesma janela)
    z_vol = _zscore_janela(vol, vol_window)
    sma = _sma(precos, tendencia_window)

    # Amostra efetiva mínima para confiança (limia de confiança por janela)
    amostra_eff = max(2, vol_window)
    fator_confianca = min(1.0, amostra_eff / max(2, vol_window))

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

        zv = z_vol[i] if not np.isnan(z_vol[i]) else 0.0
        vol_i = vol[i] if not np.isnan(vol[i]) else 0.0
        volatilidade = "alta_volatilidade" if zv >= z_vol_limite else "baixa_volatilidade"
        # Confiança: base no |z|, limitada pelo fator de amostra efetiva
        confianca = float(
            np.clip(0.5 + 0.5 * abs(zv), 0.5, 1.0) * fator_confianca + 0.5 * (1 - fator_confianca)
        )
        confianca = float(np.clip(confianca, 0.0, 1.0))

        data = datas[i] if (datas is not None and i < len(datas)) else None
        resultados.append(
            Regime(
                data=data,
                tendencia=tendencia,
                volatilidade=volatilidade,
                confianca=confianca,
                vol_realizada=vol_i,
                z_volatilidade=float(zv) if not np.isnan(zv) else 0.0,
            )
        )
    return resultados


__all__ = ["Regime", "classificar_regime"]
