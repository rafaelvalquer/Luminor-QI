"""Estratégias que combinam dados fundamentais (CVM, ponto no tempo) com sinais técnicos.

Cada estratégia usa o BancoCVM para consultar dados fundamentais da empresa
na data de referência (point-in-time: divulgacao mais recente disponível antes
da data do sinal) e combina um filtro fundamental com um sinal técnico causal.

Princípios:
- Sem look-ahead: só dados divulgados até a data do sinal.
- Causal: sinal usa apenas preços até i.
- Filtro fundamental: se não passar, fica em CDI (sinal 0).
"""

from __future__ import annotations

from typing import Callable, Sequence

import numpy as np

from core.strategies.strategies import (
    reversao_media,
    sma_cross,
    turtle_trading,
)
from core.technical_engine.indicators import momentum as _mom_ind, roc as _roc_ind
from integrations.fundamentals.cvm.integration import BancaCVM, DadoFundamental


class FiltroFundamental:
    """Aplica filtro fundamental point-in-time sobre um sinal técnico."""

    def __init__(
        self,
        banco: BancaCVM,
        empresa_alvo: str,
        tipo: str = "DFP",
        cdi_fallback: bool = True,
    ):
        self.banco = banco
        self.empresa_alvo = empresa_alvo
        self.tipo = tipo
        self.cdi_fallback = cdi_fallback

    def passar(self, dt_ref: str) -> bool:
        """Retorna True se a empresa passa no filtro fundamental na data dt_ref."""
        dado = self.banco.dados_no_tempo(self.empresa_alvo, dt_ref, self.tipo)
        if dado is None:
            return False
        return self._avaliar(dado)

    def _avaliar(self, dado: dict) -> bool:
        raise NotImplementedError


class FiltroROICPositivo(FiltroFundamental):
    """Filtro: ROIC (EBIT / Ativo Total) positivo e acima de limiar."""

    def __init__(
        self,
        banco: BancaCVM,
        empresa_alvo: str,
        tipo: str = "DFP",
        limiar: float = 0.05,
    ):
        super().__init__(banco, empresa_alvo, tipo)
        self.limiar = limiar

    def _avaliar(self, dado: dict) -> bool:
        ebit = dado.get("ebit", 0.0)
        ativo = dado.get("ativo_total", 0.0)
        if ativo <= 0:
            return False
        roic = ebit / ativo
        return roic >= self.limiar


class FiltroValoreBaixo(FiltroFundamental):
    """Filtro: empresa descontada (lucro/ativo baixo -> barato) ou margem positiva."""

    def __init__(
        self,
        banco: BancaCVM,
        empresa_alvo: str,
        tipo: str = "DFP",
        margem_min: float = 0.0,
    ):
        super().__init__(banco, empresa_alvo, tipo)
        self.margem_min = margem_min

    def _avaliar(self, dado: dict) -> bool:
        margem = dado.get("margem_liquida", 0.0)
        return margem >= self.margem_min


class FiltroQualidade(FiltroFundamental):
    """Filtro de qualidade: ROE > 0 e margem líquida > 0."""

    def __init__(
        self,
        banco: BancaCVM,
        empresa_alvo: str,
        tipo: str = "DFP",
        roe_min: float = 0.0,
        margem_min: float = 0.0,
    ):
        super().__init__(banco, empresa_alvo, tipo)
        self.roe_min = roe_min
        self.margem_min = margem_min

    def _avaliar(self, dado: dict) -> bool:
        roe = dado.get("roe", 0.0)
        margem = dado.get("margem_liquida", 0.0)
        return roe >= self.roe_min and margem >= self.margem_min


def _dt_ref_str(ts) -> str:
    """Converte timestamp/data para string YYYY-MM-DD."""
    import pandas as pd

    d = pd.Timestamp(ts)
    return d.strftime("%Y-%m-%d")


def roic_momentum(
    precos: Sequence[float],
    i: int,
    banco: BancaCVM | None,
    empresa_alvo: str,
    datas: Sequence,
    window: int = 20,
    tipo: str = "DFP",
    limiar_roic: float = 0.05,
    high: Sequence[float] | None = None,
    low: Sequence[float] | None = None,
) -> int:
    """ROIC + Momentum.

    Filtro fundamental: ROIC (EBIT/Ativo) >= limiar_roic (dados CVM PIT).
    Sinal técnico: momentum (preço atual vs preço há `window` períodos).
    Se falhar no filtro fundamental: 0 (CDI).
    """
    if banco is None:
        return 0
    dt_ref = _dt_ref_str(datas[i])
    filtro = FiltroROICPositivo(banco, empresa_alvo, tipo=tipo, limiar=limiar_roic)
    if not filtro.passar(dt_ref):
        return 0
    # Momentum: preço atual vs preço há window períodos
    if i < window:
        return 0
    base = float(np.asarray(precos, dtype=float)[i - window])
    atual = float(np.asarray(precos, dtype=float)[i])
    if base <= 0:
        return 0
    if atual > base:
        return 1
    if atual < base:
        return -1
    return 0


def valor_reversao(
    precos: Sequence[float],
    i: int,
    banco: BancaCVM | None,
    empresa_alvo: str,
    datas: Sequence,
    window: int = 20,
    z: float = 1.0,
    tipo: str = "DFP",
    margem_min: float = 0.0,
    high: Sequence[float] | None = None,
    low: Sequence[float] | None = None,
) -> int:
    """Valuation + Reversão à Média.

    Filtro fundamental: margem líquida >= margem_min (dados CVM PIT).
    Sinal técnico: reversão à média (z-score do preço vs média móvel).
    """
    if banco is None:
        return 0
    dt_ref = _dt_ref_str(datas[i])
    filtro = FiltroValoreBaixo(banco, empresa_alvo, tipo=tipo, margem_min=margem_min)
    if not filtro.passar(dt_ref):
        return 0
    if i < window:
        return 0
    janela = [float(x) for x in np.asarray(precos, dtype=float)[i - window + 1 : i + 1]]
    media = sum(janela) / len(janela)
    var = sum((x - media) ** 2 for x in janela) / len(janela)
    desvio = var ** 0.5
    if desvio <= 0:
        return 0
    zscore = (janela[-1] - media) / desvio
    if zscore < -z:
        return 1
    if zscore > z:
        return -1
    return 0


def qualidade_turtle(
    precos: Sequence[float],
    i: int,
    banco: BancaCVM | None,
    empresa_alvo: str,
    datas: Sequence,
    entry_w: int = 20,
    exit_w: int = 10,
    tipo: str = "DFP",
    roe_min: float = 0.0,
    margem_min: float = 0.0,
    high: Sequence[float] | None = None,
    low: Sequence[float] | None = None,
) -> int:
    """Qualidade + Turtle.

    Filtro fundamental: ROE >= roe_min E margem líquida >= margem_min (CVM PIT).
    Sinal técnico: Turtle Trading (rompimento de entry_w, saída em exit_w).
    """
    if banco is None:
        return 0
    dt_ref = _dt_ref_str(datas[i])
    filtro = FiltroQualidade(
        banco, empresa_alvo, tipo=tipo, roe_min=roe_min, margem_min=margem_min
    )
    if not filtro.passar(dt_ref):
        return 0
    if high is not None and low is not None:
        highs = np.asarray(high[: i], dtype=float)
        lows = np.asarray(low[: i], dtype=float)
    else:
        arr = np.asarray(precos[: i], dtype=float)
        highs = arr
        lows = arr
    if len(highs) < entry_w:
        return 0
    entry_hi = np.max(highs[-entry_w:])
    entry_lo = np.min(lows[-entry_w:])
    close = float(np.asarray(precos, dtype=float)[i])
    if close > entry_hi:
        return 1
    if close < entry_lo:
        return -1
    if i >= exit_w and len(highs) >= exit_w:
        exit_hi = np.max(highs[-exit_w:])
        exit_lo = np.min(lows[-exit_w:])
        if close <= exit_lo:
            return -1
        if close >= exit_hi:
            return 1
    return 0


def adaptativo_cdi(
    precos: Sequence[float],
    i: int,
    banco: BancaCVM | None,
    empresa_alvo: str,
    datas: Sequence,
    adx_w: int = 14,
    adx_trend: float = 25.0,
    adx_lateral: float = 15.0,
    tipo: str = "DFP",
    roe_min: float = 0.0,
    high: Sequence[float] | None = None,
    low: Sequence[float] | None = None,
) -> int:
    """Adaptativo Ações/CDI por Regime + Qualidade.

    - Regime de tendência (ADX >= adx_trend): Turtle (se passar filtro qualidade).
    - Regime lateral (ADX <= adx_lateral): Reversão à média (se passar filtro qualidade).
    - Regime incerto: CDI (sinal 0).
    Filtro fundamental: ROE >= roe_min (CVM PIT) para qualquer operação.
    """
    if banco is None:
        return 0
    dt_ref = _dt_ref_str(datas[i])
    filtro = FiltroQualidade(banco, empresa_alvo, tipo=tipo, roe_min=roe_min)
    if not filtro.passar(dt_ref):
        return 0

    import math

    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        from core.technical_engine.indicators import adx as _adx

        adx_arr = _adx(arr, arr, arr, window=adx_w)
        a = float(adx_arr[-1]) if len(adx_arr) > 0 else 0.0
    except Exception:
        return 0
    if not math.isfinite(a):
        return 0
    if i < max(adx_w, 20) + 2:
        return 0

    if a >= adx_trend:
        # Tendência: Turtle
        if high is not None and low is not None:
            highs = np.asarray(high[: i], dtype=float)
            lows = np.asarray(low[: i], dtype=float)
        else:
            highs = arr
            lows = arr
        entry_w = 20
        if len(highs) < entry_w:
            return 0
        entry_hi = np.max(highs[-entry_w:])
        entry_lo = np.min(highs[-entry_w:])
        close = float(arr[-1])
        if close > entry_hi:
            return 1
        if close < entry_lo:
            return -1
        return 0
    if a <= adx_lateral:
        # Lateral: Reversão à média
        return reversao_media(precos, i, window=20, z=1.0)
    return 0


# Registro para descoberta automatizada
FUNDAMENTAL_TECHNICAL: dict[str, Callable[..., int]] = {
    "roic_momentum": roic_momentum,
    "valor_reversao": valor_reversao,
    "qualidade_turtle": qualidade_turtle,
    "adaptativo_cdi": adaptativo_cdi,
}


def lista_estrategias_fundamental_tecnica() -> list[str]:
    return list(FUNDAMENTAL_TECHNICAL.keys())
