"""Stock Intelligence Engine (P14).

Inteligência individual por ativo: consolida, de forma causal e sem vazamento,
indicadores de preço (tendência/média móvel/volatilidade) e, quando fornecida
uma série de retornos, a probabilidade de valorização (frequência empírica),
produzindo um resumo explicativo com confiança e separação real/sintético.

Nenhum dado real é presumido: opera sobre séries fornecidas; se não indicado,
marca como sintético.
"""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

import numpy as np

from core.live_market_intelligence.engine import calcular_features
from core.probability_engine.engine import probabilidade_valorizacao
from core.stock_intelligence.models import ResumoInteligenciaAtivo


def _resumo_texto(
    ticker: str,
    tendencia: str,
    media: float | None,
    ultimo: float | None,
    vol: float | None,
    prob: float | None,
    n: int,
) -> str:
    partes = [f"{ticker}: {n} observações."]
    if media is not None and ultimo is not None:
        partes.append(f"último {ultimo:.2f} vs SMA {media:.2f} ({tendencia}).")
    if vol is not None:
        partes.append(f"volatilidade (log) ≈ {vol:.4f}.")
    if prob is not None:
        partes.append(f"prob. valorização (hist.) ≈ {prob:.1%}.")
    return " ".join(partes)


def construir_resumo(
    precos: Sequence[tuple[datetime, float]],
    ticker: str,
    retornos: Sequence[float] | None = None,
    agora: datetime | None = None,
    window: int = 10,
    eh_sintetico: bool = True,
) -> ResumoInteligenciaAtivo | None:
    """Constrói o resumo de inteligência de um ativo (causal, sem look-ahead).

    Args:
        precos: sequência (timestamp, preco) — só usa até `agora`.
        ticker: identificador do ativo.
        retornos: opcional; se fornecido, calcula prob. de valorização (hist.).
        agora: instante de referência (default: último timestamp usado).
        window: janela da média móvel.
        eh_sintetico: separação explícita real/sintético.

    Returns:
        ResumoInteligenciaAtivo ou None se não houver dados válidos até `agora`.

    """
    # Filtra até agora e ordena
    pares = [(t, p) for (t, p) in precos if agora is None or t <= agora]
    if not pares:
        return None
    pares = sorted(pares, key=lambda x: x[0])
    if len(pares) < 2:
        return None

    # Features causais (reutiliza P13)
    feats = calcular_features(pares, agora=agora or pares[-1][0], window=window)
    if feats is None:
        return None
    feats.ticker = ticker

    # Probabilidade de valorização: causalidade — usa preços ATÉ `agora`.
    # Se `agora` é fornecido, deriva retornos da série filtrada (nunca futuros);
    # aceita `retornos` externo apenas quando `agora` é None (série já é passada).
    prob = None
    precos_ate = [p for _, p in pares]
    if len(precos_ate) >= 2:
        if agora is None and retornos is not None and len(retornos) > 0:
            serie_ret = list(retornos)
        else:
            serie_ret = [
                (precos_ate[i] - precos_ate[i - 1]) / precos_ate[i - 1]
                for i in range(1, len(precos_ate))
                if precos_ate[i - 1] > 0
            ]
        if serie_ret:
            pv = probabilidade_valorizacao(serie_ret, ativo=ticker)
            prob = pv.prob_valorizacao

    # Confiança: mais observações e tendência definida → maior
    dados_factor = min(1.0, len(pares) / 20.0)
    clareza = {"alta": 1.0, "baixa": 1.0, "lateral": 0.3, "indeterminado": 0.1}.get(
        feats.tendencia, 0.1
    )
    confianca = float(np.clip(0.3 + 0.5 * dados_factor * clareza, 0.0, 1.0))

    resumo = _resumo_texto(
        ticker,
        feats.tendencia,
        feats.media_movel,
        feats.ultimo_preco,
        feats.volatilidade,
        prob,
        len(pares),
    )

    advertencias: list[str] = []
    if eh_sintetico:
        advertencias.append("Dados marcados como SINTÉTICOS (não reais).")
    if len(pares) < window:
        advertencias.append(
            f"Poucas observações ({len(pares)} < janela {window}); confiança limitada."
        )
    if prob is None:
        advertencias.append("Sem série de retornos fornecida; prob. de valorização não calculada.")

    return ResumoInteligenciaAtivo(
        ticker=ticker,
        timestamp=pares[-1][0],
        n_obs=len(pares),
        ultimo_preco=feats.ultimo_preco,
        media_movel=feats.media_movel,
        volatilidade=feats.volatilidade,
        tendencia=feats.tendencia,
        prob_valorizacao=prob,
        eh_sintetico=eh_sintetico,
        resumo=resumo,
        confianca=confianca,
        componentes={
            "tendencia": feats.tendencia,
            "volatilidade": feats.volatilidade,
            "media_movel": feats.media_movel,
            "prob_valorizacao": prob,
        },
        advertencias=advertencias,
    )


__all__ = ["ResumoInteligenciaAtivo", "construir_resumo"]
