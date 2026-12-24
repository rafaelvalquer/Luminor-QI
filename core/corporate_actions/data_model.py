"""V7.4 — Modelo de dados e registro de eventos corporativos (ETAPA 3/9).

Registro por evento com os campos obrigatorios (ID, identificador permanente,
ticker na data, ISIN/CNPJ/classe, tipo, datas anuncio/disponibilizacao/aprovacao/
com/ex/efetiva/pagamento, fator, quantidades, valor/acao, moeda, fonte/URL/hash,
versao, status/confidence, historico). Decimal para valores, fator racional/decimal
preciso.

Registro com status: CONFIRMADO / PENDENTE_CONFIRMACAO / QUARENTENA / RECHEIO.
Aplicacao so para CONFIRMADO e idempotentes (mesmo evento nao aplicado 2x).
Eventos futuros (data_ex > data_simulacao) NAO sao aplicados em backtests PIT.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal
from enum import Enum
from typing import Iterable


class StatusEvento(Enum):
    CONFIRMADO = "confirmado"
    PENDENTE = "pendente_confirmacao"
    QUARENTENA = "quarentena"
    RECHEIO = "recebio_nao_confirmado"


class TipoEvento(Enum):
    DESDOBRAMENTO = "desdobramento"
    GRUPAMENTO = "grupamento"
    BONIFICACAO = "bonificacao"
    DIVIDENDO = "dividendo"
    JCP = "jcp"
    RESTITUICAO = "restituicao"
    SUBSCRICAO = "subscricao"
    DIREITOS_PREFERENCIAIS = "direitos_preferenciais"
    ALTERACAO_TICKER = "alteracao_ticker"
    INCORPORACAO = "incorporacao"
    FUSAO = "fusao"
    CISAO = "cisao"
    CONVERSAO_CLASSE = "conversao_classe"
    CANCELAMENTO = "cancelamento"
    RESGATE = "resgate"
    OUTRO = "outro"


@dataclass
class EventoCorporativo:
    id: str
    instrumento_id: str  # identificador permanente (ex. ISIN ou code interno)
    ticker_data: str
    isin: str | None = None
    cvm_code: str | None = None
    cnpj: str | None = None
    classe: str | None = None
    tipo: TipoEvento = TipoEvento.OUTRO
    data_anuncio: date | None = None
    data_disponibilizacao: date | None = None
    data_aprovacao: date | None = None
    data_com: date | None = None
    data_ex: date | None = None
    data_efetiva: date | None = None
    data_pagamento: date | None = None
    # fator de conversao de capital (desdobramento/grupamento/bonificacao): Decimal
    fator: Decimal | None = None
    qtd_anterior: Decimal | None = None
    qtd_posterior: Decimal | None = None
    valor_por_acao: Decimal | None = None  # provento/JCP por acao (Decimal)
    moeda: str = "BRL"
    fonte: str | None = None
    url_documento: str | None = None
    hash_documento: str | None = None
    versao: int = 1
    status: StatusEvento = StatusEvento.PENDENTE
    confianca: str = "baixa"  # baixa/media/alta
    observacao: str = ""
    historico: list = field(default_factory=list)

    def e_confirmado(self) -> bool:
        return self.status is StatusEvento.CONFIRMADO


def fator_desdobramento(qtd_ant: Decimal, qtd_post: Decimal) -> Decimal:
    """F = qtd_posterior / qtd_anterior (Decimal)."""
    if qtd_ant == 0:
        raise ValueError("qtd_anterior zero")
    return qtd_post / qtd_ant


def ajustar_preco_evento(preco: Decimal, fator: Decimal | None) -> Decimal:
    """Precoc teorico apos evento de capital: P / F (desdobramento/grupamento/bonif).
    Para bonus F>1 divide? Nao: bonificacao aumenta qtd e reduz preco por F. Usar F=fator.
    """
    if fator is None or fator == 0:
        return preco
    return preco / fator


def aplicar_fator_evento(qtd: Decimal, fator: Decimal | None) -> Decimal:
    """Q_nova = Q_antiga * F."""
    if fator is None:
        return qtd
    return qtd * fator


def preservar_valor_evento(preco_ant: Decimal, qtd_ant: Decimal, fator: Decimal | None,
                           preco_post: Decimal | None = None) -> Decimal:
    """Valor de patrimonio antes/depois esperado (preservacao sem variacao real).
    retorna valor_post = qtd_ant * fator * (preco_ant / fator) = qtd_ant*preco_ant.
    Com preco_post fornecido, valida qtd_post*preco_post ~ qtd_ant*preco_ant."""
    qtd_post = aplicar_fator_evento(qtd_ant, fator)
    valor_ant = qtd_ant * preco_ant
    if preco_post is None:
        return valor_ant
    valor_post = qtd_post * preco_post
    return valor_post


@dataclass
class RegistroEventos:
    """Registro idempotent e PIT: aplica apenas eventos CONFIRMADOS com data_ex
    <= data_simulacao. Mesmo evento (mesmo id) aplicado uma unica vez."""
    eventos: list = field(default_factory=list)
    _aplicados: set = field(default_factory=set)

    def adicionar(self, ev: EventoCorporativo) -> None:
        if not any(e.id == ev.id for e in self.eventos):
            self.eventos.append(ev)

    def ev_por_id(self) -> dict:
        return {e.id: e for e in self.eventos}

    def fatores_ate(self, data_simulacao: date, instrumento_id: str) -> list[tuple[EventoCorporativo, Decimal]]:
        """Fatores de CAPITAL (sem proventos) para o instrumento ate a data (PIT).

        Só CONFIRMADOS com data_ex/efetiva <= data_simulacao, ordenados por data_ex.
        Proventos (dividendo/JCP) nao entram como fator de preco (sao fluxo).
        """
        fatores = []
        for e in sorted(self.eventos, key=lambda x: (x.data_ex or date.min)):
            if e.instrumento_id != instrumento_id:
                continue
            if e.status is not StatusEvento.CONFIRMADO:
                continue
            base = e.data_ex or e.data_efetiva
            if base is None or base > data_simulacao:
                continue  # futuro -> nao aplica (PIT)
            if e.tipo in (TipoEvento.DESDOBRAMENTO, TipoEvento.GRUPAMENTO,
                        TipoEvento.BONIFICACAO, TipoEvento.CONVERSAO_CLASSE):
                if e.fator is not None:
                    fatores.append((e, e.fator))
        return fatores

    def fatores_aplicar_sequencial(self, data_simulacao: date, instrumento_id: str):
        """Fatores ainda NAO aplicados (idempotente): para aplicacao sequencial.

        Retorna (evento, fator) dos confirmados <= data que nao estao em _aplicados,
        em ordem cronologica. Chame marcar_aplicado ao aplicar cada um.
        """
        return [(e, f) for (e, f) in self.fatores_ate(data_simulacao, instrumento_id)
                if e.id not in self._aplicados]

    def marcar_aplicado(self, event_id: str) -> None:
        self._aplicados.add(event_id)

    def fator_composto_ate(self, data_simulacao: date, instrumento_id: str) -> Decimal:
        f = Decimal(1)
        for ev, fator in self.fatores_ate(data_simulacao, instrumento_id):
            f *= fator
        return f
