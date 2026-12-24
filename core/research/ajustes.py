"""Integridade histórica e ajuste de eventos corporativos (V6.2 / ETAPA 1).

Não elimina movimentos extremos legítimos. Classifica e, quando há evidência
aritmética (razão de preço e de volume financeiro coerente), ajusta preços
passados do desdobramento/grupamento/bonificação (ajuste retrospectivo) e
preserva o preço bruto em série separada.

Regras:
- Preço bruto: `candles` originais (COTAHIST, sem ajuste).
- Preço ajustado: divisão/multiplicação pelo fator do evento para datas anteriores
  ao ex; OHLC consistente; volume financeiro (voltot) preservado (valor já é
  comparável); quantidade de ações ajustada para comparabilidade de liquidez.
- Retorno total: inclui proventos quando fornecidos (dado ausente => série de
  preço, classificada como "sem proventos", nunca inventada).
- Quarentena: eventos suspeitos sem evidência suficiente ficam fora do ajuste e
  são registrados, com período afetado isolado na análise.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Iterable, Sequence

from core.research.dados import Candle

# Fatores "limpos" comuns de desdobramento/grupamento/bonificação.
_FATORES = (1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 10.0, 15.0, 20.0, 50.0, 100.0)


@dataclass
class EventoCorporativo:
    ticker: str
    tipo: str  # desdobramento | grupamento | bonificacao
    data_ex: date
    fator: float  # >1: desdobramento (preço /fator antes), <1: grupamento? normalizado >1
    valor: float = 0.0
    origem: str = "COTAHIST inferido"
    versao: int = 1
    confianca: str = "média"
    evidencia: dict = field(default_factory=dict)


@dataclass
class ResultadoIntegridade:
    ticker: str
    n_candles: int
    duplicados: int
    datas_ausentes: int  # pregões feriados não são erro; contagem de saltos > 7 dias
    saltos_grandes: int
    ohlc_invalidos: int
    precos_nao_positivos: int
    volume_zero: int
    volume_financeiro_zero: int
    extremos: list[dict]
    eventos_suspects: list[EventoCorporativo]
    quarentena: list[dict]
    avisos: list[str] = field(default_factory=list)


def _f(x: object, default: float = 0.0) -> float:
    try:
        return float(x)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return default


def _rat_limpo(ratio: float) -> float | None:
    """Arredonda ratio para um fator limpo dentro de 15%."""
    if ratio <= 0:
        return None
    for f in _FATORES:
        if abs(ratio - f) / f <= 0.15:
            return f
    return None


def detectar_eventos(
    candles: Sequence[Candle],
    *,
    min_ret: float = 0.20,
    vol_ratio_min: float = 0.40,
    vol_ratio_max: float = 4.00,
    min_volume_financeiro: float = 1e5,
    aceitar_atuais: tuple[float, ...] = (2.0, 3.0, 4.0, 5.0, 6.0, 10.0, 15.0, 20.0, 50.0, 100.0),
) -> list[EventoCorporativo]:
    """Detecta desdobramentos/grupamentos por razão preço/volume financeiro.

    Confirma só fatores >= 2 (fatores 1.5 vão para quarentena) e exige volume
    financeiro relevante (evita artefatos de iliquidez). Razão de volume
    financeiro dentro de [vol_ratio_min, vol_ratio_max] (o valor é comparável
    em desdobramentos, mas o ruído de volume permite faixa).
    """
    if len(candles) < 2:
        return []
    eventos: list[EventoCorporativo] = []
    for prev, cur in zip(candles, candles[1:]):
        if prev.fechamento <= 0 or cur.fechamento <= 0:
            continue
        ret = cur.fechamento / prev.fechamento - 1.0
        if abs(ret) < min_ret:
            continue
        vf_prev = prev.volume_financeiro if prev.volume_financeiro > 0 else prev.volume * prev.fechamento
        vf_cur = cur.volume_financeiro if cur.volume_financeiro > 0 else cur.volume * cur.fechamento
        if vf_prev <= 0 or vf_cur <= 0:
            continue
        if min(vf_prev, vf_cur) < min_volume_financeiro:
            continue
        ratio_vf = vf_cur / vf_prev
        if not (vol_ratio_min <= ratio_vf <= vol_ratio_max):
            continue
        if cur.fechamento < prev.fechamento:
            factor = prev.fechamento / cur.fechamento
            tipo = "desdobramento"
        else:
            factor = cur.fechamento / prev.fechamento
            tipo = "grupamento"
        factor_limpo = _rat_limpo(factor)
        if factor_limpo is None:
            continue
        if factor_limpo not in aceitar_atuais:
            continue
        if abs(factor - factor_limpo) / factor_limpo > 0.08:
            continue
        confianca = "alta" if abs(factor - factor_limpo) / factor_limpo < 0.02 else "média"
        eventos.append(EventoCorporativo(
            ticker=cur.codbdi or "",
            tipo=tipo,
            data_ex=cur.data,
            fator=factor_limpo,
            origem="COTAHIST inferido (razão preço/volume financeiro)",
            confianca=confianca,
            evidencia={
                "preco_anterior": prev.fechamento,
                "preco_atual": cur.fechamento,
                "retorno": ret,
                "volume_financeiro_anterior": vf_prev,
                "volume_financeiro_atual": vf_cur,
                "ratio_volume_financeiro": ratio_vf,
                "fator_bruto": factor,
            },
        ))
    return eventos


def _fator_pre_evento(eventos: Sequence[EventoCorporativo], d: date) -> float:
    fator = 1.0
    for e in eventos:
        if d < e.data_ex:  # ajuste retrospectivo: datas ANTES ao ex recebem o fator
            if e.tipo == "desdobramento":
                fator /= e.fator
            elif e.tipo == "grupamento":
                fator *= e.fator
            elif e.tipo == "bonificacao":
                fator /= e.fator
    return fator


def ajustar_serie(
    candles: Sequence[Candle],
    eventos: Sequence[EventoCorporativo],
) -> tuple[list[Candle], list[dict]]:
    """Retorna (série ajustada, manifesto de ajustes).

    O ajuste é retrospectivo (preços antes do ex divididos/multiplicados pelo
    fator). Preço bruto é preservado no manifesto. Volume financeiro é
    preservado (valor); quantidade de ações é ajustada para comparabilidade.
    """
    ajustados: list[Candle] = []
    manifesto: list[dict] = []
    for c in candles:
        fator = _fator_pre_evento(eventos, c.data)
        if fator == 1.0:
            ajustados.append(c)
            continue
        # copia ajustando OHLC pelo fator (multiplicativo)
        a = _copy_with_prices(c, c.abertura * fator, c.maxima * fator,
                             c.minima * fator, c.fechamento * fator)
        # quantidade de ações: ajusta pelo fator para manter valor total
        # consistente com o volume financeiro reportado (que é valor).
        a.volume = int(round(c.volume * fator))
        ajustados.append(a)
        manifesto.append({
            "data": c.data.isoformat(),
            "fator_prec": fator,
            "preco_bruto": c.fechamento,
            "preco_ajustado": c.fechamento * fator,
        })
    return ajustados, manifesto


def _copy_with_prices(c: Candle, a: float, mx: float, mn: float, cl: float) -> Candle:
    import copy as _copy

    novo = _copy.copy(c)
    novo.abertura = a
    novo.maxima = mx
    novo.minima = mn
    novo.fechamento = cl
    # volume financeiro é valor reportado; preservamos.
    # volume (ações): ajusta para refletir o número de ações equivalente.
    # O preço mudou por fator; o número de ações deve mudar por 1/fator para
    # manter o mesmo valor. Mas volume_financeiro já é valor, então mantemos.
    return novo


def serie_retorno_total(
    precos: Sequence[tuple[date, float]],
    proventos: Sequence[tuple[date, float]] | None = None,
) -> list[tuple[date, float]]:
    """Retorno total por período: (P_t + D_t - P_{t-1}) / P_{t-1}.

    `proventos` é sequência (data, valor_por_acao). Se None, retorna retorno
    de preço (sem proventos) — explicitamente "sem proventos", sem zero-falsa.
    """
    prov: dict[date, float] = {}
    if proventos:
        for d, v in proventos:
            prov[d] = prov.get(d, 0.0) + v
    out: list[tuple[date, float]] = []
    prev_p: float | None = None
    for d, p in precos:
        if prev_p is None or prev_p <= 0:
            out.append((d, 0.0))
        else:
            out.append((d, (p + prov.get(d, 0.0) - prev_p) / prev_p))
        prev_p = p
    return out


def integridade(candles: Sequence[Candle], ticker: str = "") -> ResultadoIntegridade:
    """Relatório de qualidade por ativo (sem julgar eventos como erro)."""
    duplicados = len(candles) - len({c.data for c in candles})
    ohlc_invalidos = 0
    nao_positivos = 0
    volume_zero = 0
    vf_zero = 0
    extremos: list[dict] = []
    saltos = 0
    prev_close: float | None = None
    prev_data: date | None = None
    prev_vf: float | None = None
    for c in candles:
        if min(c.abertura, c.maxima, c.minima, c.fechamento) <= 0:
            nao_positivos += 1
        if c.maxima < c.minima or c.maxima < max(c.abertura, c.fechamento) or c.minima > min(c.abertura, c.fechamento):
            ohlc_invalidos += 1
        if c.volume == 0:
            volume_zero += 1
        if c.volume_financeiro == 0:
            vf_zero += 1
        if prev_close and prev_close > 0 and c.fechamento > 0:
            ret = c.fechamento / prev_close - 1.0
            if abs(ret) > 0.20:
                extremos.append({
                    "data": c.data.isoformat(), "retorno": ret,
                    "fechamento_anterior": prev_close, "fechamento": c.fechamento,
                    "volume_financeiro_anterior": prev_vf, "volume_financeiro": c.volume_financeiro,
                })
        if prev_data is not None:
            dias = (c.data - prev_data).days
            if dias > 7:
                saltos += 1
        prev_close = c.fechamento if c.fechamento > 0 else prev_close
        prev_data = c.data
        prev_vf = c.volume_financeiro
    avisos: list[str] = []
    if duplicados:
        avisos.append(f"datas duplicadas: {duplicados}")
    if ohlc_invalidos:
        avisos.append(f"OHLC inconsistentes: {ohlc_invalidos}")
    if nao_positivos:
        avisos.append(f"preços não positivos: {nao_positivos}")
    if saltos:
        avisos.append(f"saltos de calendário > 7 dias: {saltos} (feriados/feriado prolongado — verificar)")
    return ResultadoIntegridade(
        ticker=ticker, n_candles=len(candles), duplicados=duplicados,
        datas_ausentes=0, saltos_grandes=saltos, ohlc_invalidos=ohlc_invalidos,
        precos_nao_positivos=nao_positivos, volume_zero=volume_zero,
        volume_financeiro_zero=vf_zero, extremos=extremos,
        eventos_suspects=detectar_eventos(candles), quarentena=[],
        avisos=avisos,
    )


def classificar_eventos(
    candles: Sequence[Candle], min_ret: float = 0.20
) -> tuple[list[EventoCorporativo], list[dict]]:
    """Divide eventos confirmados (ajustáveis) e quarentena (sem evidência)."""
    confirmados = detectar_eventos(candles, min_ret=min_ret)
    quarentena: list[dict] = []
    # Move extrema sem confirmação de volume para quarentena
    vistos = {e.data_ex for e in confirmados}
    for e in integridade(candles).extremos:
        d = date.fromisoformat(e["data"])
        if d in vistos:
            continue
        # já está em extremos; verificar se há movimento de volume sugestivo
        quarentena.append({
            "data": e["data"], "motivo": "extremo sem confirmação de volume/limpo",
            "retorno": e["retorno"],
        })
    return confirmados, quarentena


__all__ = [
    "EventoCorporativo", "ResultadoIntegridade", "detectar_eventos",
    "ajustar_serie", "serie_retorno_total", "integridade", "classificar_eventos",
]
