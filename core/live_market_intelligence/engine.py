"""Live Market Intelligence Engine (P13).

Combina sinais ao vivo (snapshot, tendência/indicadores, volatilidade/risco)
para produzir um score de convicção e uma recomendação intrapológica, com
explicabilidade e advertência de que NÃO é ordem de operação real.

Regras:
- Causal: usa apenas preços com timestamp <= agora (sem look-ahead).
- Score em [-1, 1] a partir de tendência (normalizada) e risco (penaliza
  volatilidade alta); componentes explícitos.
- Recomendação por faixas de score com confiança proporcionada à consistência
  (ex.: quanto mais dados e menos ambiguidade).
- Nunca executa operações; é recomendação/sinal para simulação.
"""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

import numpy as np

from core.live_market_intelligence.models import (
    FeatureLive,
    PainelInteligencia,
    Recomendacao,
)


def _media_movel(valores: np.ndarray, window: int) -> float | None:
    if len(valores) < window or window <= 0:
        return None
    return float(np.mean(valores[-window:]))


def _volatilidade_log(precos: np.ndarray) -> float | None:
    if len(precos) < 3:
        return None
    rets = np.diff(np.log(precos))
    rets = rets[~np.isnan(rets)]
    if len(rets) < 2:
        return None
    return float(np.std(rets, ddof=1))


def _classificar_tendencia(media: float | None, ultimo: float | None) -> str:
    if media is None or ultimo is None or media == 0:
        return "indeterminado"
    if ultimo > media * 1.005:
        return "alta"
    if ultimo < media * 0.995:
        return "baixa"
    return "lateral"


def calcular_features(
    preco_snapshots: Sequence[tuple[datetime, float]],
    agora: datetime,
    window: int = 10,
) -> FeatureLive | None:
    """Calcula features causais a partir de (timestamp, preco) até `agora`.

    Descarta preços com timestamp > agora (look-ahead) e ordena cronologicamente.
    """
    # Filtra até agora e ordena
    pares = [(t, p) for (t, p) in preco_snapshots if t <= agora]
    if not pares:
        return None
    pares = sorted(pares, key=lambda x: x[0])
    precos = np.array([p for _, p in pares], dtype=float)
    if len(precos) < 2:
        return None
    media = _media_movel(precos, window)
    vol = _volatilidade_log(precos)
    ultimo = float(precos[-1])
    tendencia = _classificar_tendencia(media, ultimo)
    return FeatureLive(
        ticker="",  # preenchido pelo chamador se necessário
        timestamp=pares[-1][0],
        n_precoes=len(precos),
        media_movel=media,
        ultimo_preco=ultimo,
        volatilidade=vol,
        tendencia=tendencia,
        eh_sintetico=False,
    )


def _componentes_tendencia(tendencia: str) -> float:
    return {"alta": 1.0, "baixa": -1.0, "lateral": 0.0, "indeterminado": 0.0}.get(tendencia, 0.0)


def gerar_painel(
    features: FeatureLive,
    volatilidade_referencia: float = 0.02,
    limiar_score: float = 0.3,
) -> PainelInteligencia:
    """Gera o painel (score/recomendação/confiança) a partir das features.

    score = 0.7 * tendencia_normalizada - 0.3 * risco_normalizado
      - tendência em {-1, 0, +1}
      - risco normalizado clip(vol / referencia, 0, 1) (penaliza volatilidade alta)
    confiança baseada em n_precoes (mais dados → mais confiança) e clareza
    da tendência (lateral reduz).
    """
    t = _componentes_tendencia(features.tendencia)
    # Normaliza volatilidade (clip)
    if features.volatilidade is None:
        risco_n = 0.5
    else:
        risco_n = float(
            np.clip(features.volatilidade / max(volatilidade_referencia, 1e-9), 0.0, 1.0)
        )
    score = 0.7 * t - 0.3 * risco_n
    score = float(np.clip(score, -1.0, 1.0))

    # Recomendação por faixas
    if score >= limiar_score:
        rec = Recomendacao.COMPRA
    elif score <= -limiar_score:
        rec = Recomendacao.VENTILAR
    elif abs(score) < 0.1:
        rec = Recomendacao.INDETERMINADO
    else:
        rec = Recomendacao.MANTER

    # Confiança: mais dados e tendência mais clara → maior; reduz em lateral/indeterminado
    dados_factor = min(1.0, features.n_precoes / 20.0)
    if features.tendencia == "lateral":
        clareza = 0.3
    elif features.tendencia == "indeterminado":
        clareza = 0.1
    else:
        clareza = 1.0
    confianca = float(np.clip(0.3 + 0.5 * dados_factor * clareza, 0.0, 1.0))

    return PainelInteligencia(
        ticker=features.ticker,
        timestamp=features.timestamp,
        score=score,
        recomendacao=rec,
        confianca=confianca,
        componentes={
            "tendencia": t,
            "risco_normalizado": risco_n,
            "volatilidade": features.volatilidade or 0.0,
            "media_movel": features.media_movel or 0.0,
        },
        observacoes=(
            f"n={features.n_precoes}, tendencia={features.tendencia}, vol={features.volatilidade}"
        ),
    )


def painel_de_snapshots(
    snapshots_por_tempo: Sequence[tuple[datetime, float]],
    ticker: str,
    agora: datetime,
    window: int = 10,
    volatilidade_referencia: float = 0.02,
    limiar_score: float = 0.3,
) -> PainelInteligencia | None:
    """Atalho: calcula features a partir de (timestamp, preco) e gera o painel."""
    feats = calcular_features(snapshots_por_tempo, agora, window=window)
    if feats is None:
        return None
    feats.ticker = ticker
    return gerar_painel(
        feats,
        volatilidade_referencia=volatilidade_referencia,
        limiar_score=limiar_score,
    )


__all__ = [
    "FeatureLive",
    "PainelInteligencia",
    "Recomendacao",
    "calcular_features",
    "gerar_painel",
    "painel_de_snapshots",
]
