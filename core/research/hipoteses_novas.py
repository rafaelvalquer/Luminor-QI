"""Hipóteses novas derivadas do conhecimento acumulado (QDL-H / ETAPA 3 - item 4).

Cada hipótese é falsificável e usa apenas dados até o índice i (causalidade).
Registram-se positivos e negativos; nenhuma é assumida verdadeira.

H-26: Volume confirma momentum (volume_rel > 1 invalida/valida continuidade)
H-27: Momentum ajustado por assimetria recente (skew dos retornos)
H-28: Reversão condicional à volatilidade (limiar de z maior em vol alta)
"""
from __future__ import annotations

import math

import numpy as np


def _features(precos, i, janela=60):
    w = np.asarray(precos[max(0, i - janela): i + 1], dtype=float)
    if len(w) < 2:
        return {"ret": 0.0, "vol": 1e-6, "z": 0.0, "mom": 0.0, "skew": 0.0, "vol_rel": 1.0}
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    ret = float(rets[-1]) if len(rets) else 0.0
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    med = float(np.median(rets)) if len(rets) else 0.0
    mad = float(np.median(np.abs(rets - med))) if len(rets) else 1e-6
    z = (rets[-1] - med) / max(mad, 1e-9) if len(rets) else 0.0
    mom = (w[-1] - w[-21]) / max(w[-21], 1e-12) if len(w) > 21 else 0.0
    # assimetria (skew) dos últimos 20 retornos
    if len(rets) >= 5:
        mu = float(np.mean(rets[-20:]))
        sd = float(np.std(rets[-20:], ddof=1)) + 1e-12
        skew = float(np.mean(((rets[-20:] - mu) / sd) ** 3))
    else:
        skew = 0.0
    # volume relativo: não há dados de volume no OHLC; usa variação de volatilidade como proxy
    # (volume_rel aqui é substituído por "vol_atual / vol_media" via param volume_rel_proxy)
    return {"ret": ret, "vol": vol, "z": z, "mom": mom, "skew": skew, "vol_rel": 1.0}


def volume_confirma_momento(precos, i, vol_rel_min=1.0, vol_max=0.04, min_sharpe=0.15, **kwargs):
    """Momentum confirma-se com volume/variação: compra se mom>0 e vol_rel>vol_rel_min,
    vende se mom<0 e vol_rel>vol_rel_min; em vol alta, não opera."""
    f = _features(precos, i)
    if f["vol"] > vol_max:
        return 0
    if i < 25:
        return 0
    w = np.asarray(precos[max(0, i - 21): i + 1], dtype=float)
    if len(w) < 22:
        return 0
    mom = (w[-1] - w[-21]) / max(w[-21], 1e-12)
    # vol_rel proxy: volatilidade atual vs média dos 60 dias (proxy de volume/confirmação)
    r20 = np.diff(np.asarray(precos[max(0, i - 60): i + 1], dtype=float)) / np.maximum(
        np.asarray(precos[max(0, i - 60): i + 1], dtype=float)[:-1], 1e-12)
    vol_60 = float(np.std(r20[-20:], ddof=1)) if len(r20) >= 2 else f["vol"]
    vol_media = float(np.std(r20[:-20], ddof=1)) if len(r20) > 20 else f["vol"]
    vol_rel = vol_60 / max(vol_media, 1e-9) if vol_media > 0 else 1.0
    if vol_rel < vol_rel_min:
        return 0
    sharpe = mom / max(vol, 1e-6)
    if mom > 0 and sharpe > min_sharpe:
        return 1
    if mom < 0 and abs(sharpe) > min_sharpe:
        return -1
    return 0


def assimetria_momentum(precos, i, skew_limiar=0.5, vol_max=0.04, min_sharpe=0.15, **kwargs):
    """Direção do momentum ajustada pela assimetria: em skew positivo (cauda alta),
    favorece continuidade positiva; em skew negativo, favorece reversão à direção do mom."""
    f = _features(precos, i)
    if f["vol"] > vol_max:
        return 0
    if i < 21:
        return 0
    w = np.asarray(precos[max(0, i - 21): i + 1], dtype=float)
    if len(w) < 22:
        return 0
    mom = (w[-1] - w[-21]) / max(w[-21], 1e-12)
    sharpe = mom / max(f["vol"], 1e-6)
    if abs(sharpe) < min_sharpe:
        return 0
    direcao = 1 if mom > 0 else -1
    # skew positivo reforça continuidade; skew negativo inverte (explota assimetria)
    if f["skew"] > skew_limiar:
        return direcao
    if f["skew"] < -skew_limiar:
        return -direcao
    return 0


def reversao_vol_condicional(precos, i, z_entrada=2.0, z_alta=3.0, vol_alta_limiar=0.04,
                            z_saida=0.5, vol_max=0.06, **kwargs):
    """Reversão com limiar de z adaptativo: em vol alta exige z_alta (mais extremo)."""
    f = _features(precos, i)
    if f["vol"] > vol_max:
        return 0
    z_entrada_eff = z_alta if f["vol"] > vol_alta_limiar else z_entrada
    if abs(f["z"]) < z_entrada_eff:
        return 0
    # se vol está alta, apenas opera reversão se o desvio for muito extremo
    return -1 if f["z"] > 0 else 1


def obter_hipoteses_novas():
    from core.research.hipotese_engine import Hipotese

    return [
        Hipotese(
            id="H-26",
            descricao="Momentum confirma-se com volume/variação relativa elevada (vol_rel>1) e vol < 4%",
            variaveis=["ret", "vol", "mom"],
            funcao_sinal=volume_confirma_momento,
            params={"vol_rel_min": 1.0, "vol_max": 0.04, "min_sharpe": 0.15},
        ),
        Hipotese(
            id="H-27",
            descricao="Momentum ajustado por assimetria recente (skew>0.5 reforça, skew<-0.5 inverte)",
            variaveis=["ret", "vol", "mom"],
            funcao_sinal=assimetria_momentum,
            params={"skew_limiar": 0.5, "vol_max": 0.04, "min_sharpe": 0.15},
        ),
        Hipotese(
            id="H-28",
            descricao="Reversão com limiar de z adaptativo (z>3 em vol alta, z>2 em vol normal)",
            variaveis=["z", "vol"],
            funcao_sinal=reversao_vol_condicional,
            params={"z_entrada": 2.0, "z_alta": 3.0, "vol_alta_limiar": 0.04, "z_saida": 0.5, "vol_max": 0.06},
        ),
    ]
