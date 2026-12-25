"""Gestor de posicao (APM - Adaptive Position Management).

Integrado ao MotorExecucao via parametro `gestor`.
Distinguiria: entrada, manutencao, saida, ausencia de sinal.
Suporta: stop, alvo, trailing ATR, realizacao parcial.
"""
from __future__ import annotations

from typing import Any, Dict

from core.execution.models import PosicaoPaper


def _entrada_price(estado: Any, ticker: str) -> float:
    st = estado.estado.get(ticker, {})
    return float(st.get("entrada", 0.0) or 0.0)


def _stop_atr(entrada: float, atr: float, mult: float) -> float:
    return entrada - mult * atr


def gestor_stop_alvo(
    estado: Any,
    ts: object,
    precos: Dict[str, float],
    altas: Dict[str, float],
    baixas: Dict[str, float],
    aberturas: Dict[str, float],
    stop_pct: float = 0.05,
    alvo_pct: float = 0.10,
    trailing_pct: float = 0.0,
) -> None:
    """Stop fixo, alvo fixo e trailing percentual sobre posicoes abertas."""
    for ticker, st in list(estado.estado.items()):
        if st["qtd"] <= 0:
            continue
        entrada = st["entrada"]
        if entrada <= 0:
            continue
        pos = estado.posicoes.get(ticker)
        if pos is None:
            continue
        qtd = st["qtd"]
        stop = st["stop"]
        alvo = st["alvo"]
        minima = baixas.get(ticker, 0.0)
        maxima = altas.get(ticker, 0.0)
        abertura = aberturas.get(ticker, 0.0)
        preco = precos.get(ticker, 0.0)

        # atualizar trailing (sobre alta maxima desde entrada)
        if trailing_pct > 0 and maxima > 0:
            pico = getattr(pos, "pico", entrada)
            pico = max(pico, maxima)
            pos.pico = pico
            trailing_stop = pico * (1.0 - trailing_pct)
            if stop is None or trailing_stop > stop:
                stop = trailing_stop
                st["stop"] = stop

        # stop com gap (usar minima para disparo, abertura para execucao)
        if stop is not None and minima > 0 and minima <= stop:
            preco_exec = min(abertura if abertura > 0 else stop, stop)
            estado.processar(ticker, -1, preco_exec, ts, motivo="stop")
            continue

        # alvo com gap (usar maxima para disparo, abertura para execucao)
        if alvo is not None and maxima > 0 and maxima >= alvo:
            preco_exec = max(abertura if abertura > 0 else alvo, alvo)
            estado.processar(ticker, -1, preco_exec, ts, motivo="alvo")
            continue


def gestor_realizacao_parcial(
    estado: Any,
    ts: object,
    precos: Dict[str, float],
    altas: Dict[str, float],
    baixas: Dict[str, float],
    aberturas: Dict[str, float],
    etapas: list[dict] = None,
) -> None:
    """Realizacao parcial por etapas.

    `etapas`: lista de dict {"retorno": 0.02, "fracao": 0.25, "ajuste_stop": True}
    Quando o retorno da posicao atinge `retorno`, vende `fracao` da posicao.
    Uma etapa so e aplicada uma vez por trade.
    """
    if not etapas:
        return
    for ticker, st in list(estado.estado.items()):
        if st["qtd"] <= 0:
            continue
        entrada = st["entrada"]
        if entrada <= 0:
            continue
        pos = estado.posicoes.get(ticker)
        if pos is None:
            continue
        preco = precos.get(ticker, 0.0)
        if preco <= 0:
            continue
        retorno = (preco - entrada) / entrada

        realizado = getattr(pos, "parcial_realizada", 0.0)
        etapas_usadas = getattr(pos, "etapas_usadas", set())

        for etapa in etapas:
            etape_id = id(etapa)
            if etape_id in etapas_usadas:
                continue
            alvo_ret = etapa.get("retorno", 0.0)
            fracao = etapa.get("fracao", 0.0)
            if retorno >= alvo_ret:
                estado.processar_parcial(ticker, fracao, preco, ts, motivo=f"parcial_{alvo_ret:.0%}")
                etapas_usadas.add(etape_id)
                # ajustar stop para break-even se configurado
                if etapa.get("ajuste_stop", False):
                    st["stop"] = entrada
                # recarregar posicao atualizada
                pos = estado.posicoes.get(ticker)
                if pos is None:
                    break
        pos.etapas_usadas = etapas_usadas
        pos.parcial_realizada = realizado


__all__ = ["gestor_stop_alvo", "gestor_realizacao_parcial"]