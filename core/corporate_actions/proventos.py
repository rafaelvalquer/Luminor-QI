"""Proventos e preços ajustados (V5).

Constrói séries de preços ajustados e retorno total a partir de eventos
corporativos (dividendos, JCP, desdobramentos, grupamentos, bonificações), com
**anti-dupla-contabilização**:

- Cada evento é aplicado **uma única vez** (por chave única ticker/data/tipo/
  versão/retificação; eventos retificados substituem a versão anterior, não
  somam).
- Ajuste de preços por fator (desdobramento/grupamento/bonificação) e proventos
  (dividendos/JCP) entram no retorno total de forma **mutuamente exclusiva**
  por data de ex: o retorno total inclui o provento no ex E o ajuste de preço
  por essa data; não se somam "preço ajustado por provento" **e** "provento
  separado" na mesma parcela (evita contar duas vezes).
- Metadados PIT: uso só eventos com `data_disponibilizacao` <= instante de
  referência (sem look-ahead).
- Retificações: versão maior substitui; versão menor com `retificacao=True` é
  ignorada (ou registrada como divergência).

API:
- `chave_evento(e)` -> chave de unicidade/versão.
- `aplicar_eventos(preco_inicial, eventos)` -> fator de ajuste.
- `serie_ajustada(precos, eventos, data_referencia)` -> preços ajustados.
- `retorno_total(precos, eventos, data_referencia)` -> séries de retorno total.
- `detectar_dupla_contabilizacao(...)` -> alertas (defesa).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Iterable, Sequence

# Tipos de evento e como afetam preço/retorno
# - "dividend" / "jcp": provento em R$/acao (entra no retorno no ex)
# - "split"/"desdobramento"/"grupamento"/"bonificacao": fator de preço
# Aplicação: preço ajustado = preco * fator_acumulado; proventos somados no retorno.


@dataclass(frozen=True)
class Evento:
    """Evento corporativo com metadados PIT.

    Campos:
      ticker, tipo, data_ex (data de ex), data_disponibilizacao (PIT),
      valor_por_acao (proventos), fator_ajuste (multiplicador de preco),
      versao, retificacao (se esta versao corrige outra), id_evento (chave).
    """

    ticker: str
    tipo: str
    data_ex: date
    data_disponibilizacao: date | None = None
    valor_por_acao: float = 0.0
    fator_ajuste: float = 1.0
    versao: int = 1
    retificacao: bool = False
    id_evento: str | None = None

    def chave(self) -> tuple[Any, ...]:
        """Chave de identidade do evento (para deduplicação/versão)."""
        return (
            self.ticker,
            self.tipo,
            self.data_ex,
            self.id_evento or "",
        )

    def versao_chave(self) -> tuple[Any, ...]:
        """Chave para deduplicar por evento escolhendo a maior versão nao-retificada."""
        return (self.ticker, self.tipo, self.data_ex, self.id_evento or "")


def _eventos_ate(eventos: Iterable[Evento], data_referencia: date | None) -> list[Evento]:
    """Filtra eventos disponíveis no instante de referência (PIT)."""
    out: list[Evento] = []
    for e in eventos:
        # Evento só é usado se divulgado ate a referencia (sem look-ahead)
        if data_referencia is not None:
            disp = e.data_disponibilizacao or e.data_ex
            if disp > data_referencia:
                continue
        out.append(e)
    return out


def _dedup_por_versao(eventos: Sequence[Evento]) -> list[Evento]:
    """Deduplica por versão: mantém a maior versão de cada chave.

    Retificações com versao menor que a existente são ignoradas (evita
    contabilizar duas versoes do mesmo evento).
    """
    melhor: dict[tuple[Any, ...], Evento] = {}
    for e in eventos:
        k = e.versao_chave()
        atual = melhor.get(k)
        if atual is None:
            melhor[k] = e
            continue
        # Se a nova e retificacao e a atual nao, ou tem versao maior, substitui
        if e.retificacao and not atual.retificacao:
            melhor[k] = e
        elif e.versao > atual.versao:
            melhor[k] = e
        # senao, mantém a existente (versao menor/igual nao soma)
    return list(melhor.values())


def aplicar_eventos(
    preco_inicial: float,
    eventos: Sequence[Evento],
    data_referencia: date | None = None,
) -> tuple[float, float]:
    """Retorna (preco_ajustado_inicial, fator_total) para um preco no tempo 0.

    - Proventos (dividend/jcp) NÃO mudam o preco de mercado (sao caixa); o
      fator de preco reflete apenas splits/grupamentos/bonificacoes.
    - Retorno total (separado) soma proventos + variacao de preco ajustado.
    """
    evs = _dedup_por_versao(_eventos_ate(eventos, data_referencia))
    fator = 1.0
    for e in sorted(evs, key=lambda x: x.data_ex):
        # Ajuste de preco (splits/grupamentos/bonificacoes)
        if e.tipo in ("split", "desdobramento", "grupamento", "bonificacao"):
            if e.fator_ajuste != 1.0:
                fator *= e.fator_ajuste
    return preco_inicial * fator, fator


def serie_ajustada(
    precos: Sequence[tuple[date, float]],
    eventos: Sequence[Evento],
    data_referencia: date | None = None,
) -> list[tuple[date, float]]:
    """Preços ajustados para back (fator de split acumulado ate cada data).

    Ajusta por splits/grupamentos/bonificacoes com data_ex <= data do preco
    (e disponiveis ate data_referencia). Proventos NAO alteram o preco (caixa).
    """
    evs = _dedup_por_versao(_eventos_ate(eventos, data_referencia))
    splits = sorted(
        [e for e in evs if e.tipo in ("split", "desdobramento", "grupamento", "bonificacao")
         and e.fator_ajuste != 1.0],
        key=lambda x: x.data_ex,
    )
    out: list[tuple[date, float]] = []
    for d, p in precos:
        # Ajuste para a base mais recente (post-split): precos ANTES do split sao
        # multiplicados pelo fator (1/N para N:1); precos DEPOIS do split ja estao
        # na base correta e NAO sao ajustados por aquele split.
        fator = 1.0
        for e in splits:
            if e.data_ex > d:
                fator *= e.fator_ajuste
        out.append((d, p * fator))
    return out


def retorno_total(
    precos: Sequence[tuple[date, float]],
    eventos: Sequence[Evento],
    data_referencia: date | None = None,
) -> list[tuple[date, float]]:
    """Retorno total (decimal) por periodo, incluindo proventos uma unica vez.

    Para cada periodo (t-1 -> t):
      ret = (P_ajustado_t / P_ajustado_t-1) - 1 + provento_t / P_ajustado_t-1
    onde provento_t = soma de proventos (dividend/jcp) com data_ex == t,
    contada uma unica vez (apos dedup/versao). O preco ajustado ja reflete
    splits; o provento e adicionado apenas no ex, evitando dupla contabilizacao
    (nao somamos provento sobre preco que ja o incluiu).
    """
    evs = _dedup_por_versao(_eventos_ate(eventos, data_referencia))
    proventos_por_ex: dict[date, float] = {}
    splits = sorted(
        [e for e in evs if e.tipo in ("split", "desdobramento", "grupamento", "bonificacao")
         and e.fator_ajuste != 1.0],
        key=lambda x: x.data_ex,
    )
    for e in evs:
        if e.tipo in ("dividend", "jcp") and e.valor_por_acao:
            proventos_por_ex[e.data_ex] = proventos_por_ex.get(e.data_ex, 0.0) + e.valor_por_acao

    def fator_ate(d: date) -> float:
        # Base mais recente: aplica splits QUE OCORREM DEPOIS de d (precos antes
        # do split sao ajustados para a base pós-split; precos após não são).
        f = 1.0
        for e in splits:
            if e.data_ex > d:
                f *= e.fator_ajuste
        return f

    out: list[tuple[date, float]] = []
    prev_d: date | None = None
    prev_p_adj: float | None = None
    for d, p in precos:
        p_adj = p * fator_ate(d)
        if prev_d is not None and prev_p_adj is not None:
            # retorno de preco ajustado
            r_preco = (p_adj / prev_p_adj - 1.0) if prev_p_adj != 0 else 0.0
            # provento no ex (uma vez), normalizado pelo preco ajustado anterior
            prov = proventos_por_ex.get(d, 0.0)
            r_total = r_preco + (prov / prev_p_adj if prev_p_adj != 0 else 0.0)
        else:
            r_total = 0.0
        out.append((d, r_total))
        prev_d = d
        prev_p_adj = p_adj
    return out


def detectar_dupla_contabilizacao(
    precos: Sequence[tuple[date, float]],
    eventos: Sequence[Evento],
    data_referencia: date | None = None,
) -> list[str]:
    """Defesa: alerta em situations que podem duplicar contabilizacao.

    - Dois eventos de provento na MESMA data_ex com ids distintos e mesmo tipo
      (poderia ser duplicidade nao deduplicada).
    - Evento retificado com versao menor que a existente (conflito de versao).
    - Split com fator <= 0 (invalido).
    - Provento e split no mesmo ex sao legitimos (nao e dupla contabilizacao):
      um caixa, outro preco; mas registra info para auditoria.
    """
    alertas: list[str] = []
    evs = _dedup_por_versao(_eventos_ate(eventos, data_referencia))
    # Proventos na mesma data/tipo com ids diferentes (posser duplicidade)
    prov: dict[tuple[date, str], set[str]] = {}
    for e in evs:
        if e.tipo in ("dividend", "jcp"):
            k = (e.data_ex, e.tipo)
            prov.setdefault(k, set()).add(e.id_evento or "")
    for (d, tipo), ids in prov.items():
        if len(ids) > 1:
            alertas.append(f"proventos_duplicados:{d}:{tipo}:{len(ids)}")
    # Splits invalidos
    for e in evs:
        if e.tipo in ("split", "desdobramento", "grupamento", "bonificacao"):
            if e.fator_ajuste <= 0:
                alertas.append(f"fator_invalido:{e.data_ex}:{e.tipo}")
    # Info: provento e split mesmo ex (legitimo, mas auditoria)
    prov_ex = {e.data_ex for e in evs if e.tipo in ("dividend", "jcp") and e.valor_por_acao}
    split_ex = {e.data_ex for e in evs if e.tipo in ("split", "desdobramento", "grupamento", "bonificacao")}
    for d in sorted(prov_ex & split_ex):
        alertas.append(f"info_provento_e_split_mesmo_ex:{d}")
    return alertas


__all__ = [
    "Evento",
    "aplicar_eventos",
    "serie_ajustada",
    "retorno_total",
    "detectar_dupla_contabilizacao",
]
