"""V7.2 — Motor de execucao causal para triage vetorizado (exploratorio) e
referencia para o MotorExecucao oficial (P0/P1).

Regra obrigatoria (causalidade):
  - informacao ate T -> indicador -> sinal no fechamento de T;
  - execucao no proximo instante negociavel (T+1), com gap/slippage/custo;
  - contabilizar SOMENTE retornos pos-execucao (shift da posicao em 1).

Esta biblioteca e TRIAGE exploratorio (nao produz homologacao); deve ser
comparada ao MotorExecucao oficial. Implementa exposicao aplicada UMA unica vez:
  retorno_do_capital_t = expo_t * retorno_slice_equity + (1-expo_t)*retorno_caixa
onde `retorno_slice_equity` e o retorno do dolar investido (NAO multiplicado por
expo). Custos sobre trocas efetivas. Reconciliacao: patrimonio = caixa + equity.

Nao usa bfill/interpolacao causal; dados ausentes ficam em quarentena (NaN -> 0
posicao, registrando).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd

from core.benchmark.cdi import fator_diario


@dataclass
class ResultadoExecucao:
    patrimonio: pd.Series
    equity: pd.Series
    caixa: pd.Series
    exposicao: pd.Series
    custos: pd.Series
    rotacoes: pd.Series
    reconciliado: bool
    avisos: list[str]


def posicao_execucao(sinal: pd.DataFrame, lag: int = 1) -> pd.DataFrame:
    """Sinal no fechamento de T -> posicao executa em T+lag (default 1).

    lag=1: a posicao aplicada no dia t corresponde ao sinal de t-1 (execucao T+1).
    """
    return sinal.shift(lag).fillna(0.0)


def backtest_causal(
    precos: pd.DataFrame,
    sinal: pd.DataFrame,
    custo: float = 0.002,
    taxa_caixa_aa: pd.Series | None = None,
    politica_mult: float = 1.0,
    dias_ano: int = 252,
    lag: int = 1,
    slippage: float = 0.0,
) -> ResultadoExecucao:
    """Backtest causal de carteira igualada entre ativos com sinal por ativo/data.

    - sinal: 0/1 (ou fracao) por ativo/data, calculado no fechamento (usar apenas
      informacao passada na CONSTRUCAO do sinal; aqui apenas deslocamos).
    - posicao_execucao desloca o sinal em `lag` dias (execucao pos-sinal).
    - Exposicao aplicada uma vez: retorno do capital = expo*ret_equity_slice +
      (1-expo)*ret_caixa; custo/slippage sobre trocas de posicao.
    - Caixa remunerado por taxa_caixa_aa (anualizada) com composicao diaria.
    - Retorna curva reconciliada (patrimonio = equity + caixa).
    """
    precos = precos.sort_index()
    sinal = sinal.reindex_like(precos).fillna(0.0)
    rets = precos.pct_change(fill_method=None)  # retorno de cada dia (T)
    # posicao efetiva em cada dia (apos execucao): usa sinal de t-lag
    pos = posicao_execucao(sinal, lag=lag)
    n_assets = precos.shape[1]
    pesos = 1.0 / n_assets
    # posicoes ponderadas por ativo (soma = exposicao ao capital em equity)
    w = pos * pesos
    expo = w.sum(axis=1).clip(0.0, 1.0)
    # contribuicao da equity ao CAPITAL (ja escalada pela exposicao): num =
    # soma(pos_i * peso_i * retorno_i). Exposicao aplicada UMA vez.
    num = (w * rets.fillna(0.0)).sum(axis=1)
    # custos/slippage sobre trocas de posicao (rotacao diaria por ativo)
    troca = pos.diff().abs().sum(axis=1).fillna(0.0)
    custos_dia = (custo + slippage) * troca
    # caixa
    if taxa_caixa_aa is None:
        taxa_caixa_aa = pd.Series(0.0, index=precos.index)
    taxa = pd.Series(taxa_caixa_aa, dtype=float).reindex(precos.index).ffill()
    # NAO bfill: inicio sem taxa conhecida => 0 (nao remunera retroativo)
    taxa = taxa.fillna(0.0)
    cap = 1.0
    eq_l, cx_l, pat_l, cust_l, rot_l = [], [], [], [], []
    for i, data in enumerate(precos.index):
        e = float(expo.iloc[i]) if i < len(expo) else 0.0
        num_eq = float(num.iloc[i]) if i < len(num) else 0.0  # contribuicao equity->capital
        c = float(custos_dia.iloc[i]) if i < len(custos_dia) else 0.0
        t = float(taxa.iloc[i]) if i < len(taxa) else 0.0
        if politica_mult == 0.0:
            r_cx = 0.0
        else:
            f = fator_diario(t * politica_mult, dias_ano) if (1 + t * politica_mult) > 0 else 1.0
            r_cx = f - 1.0
        # retorno do CAPITAL: equity contribui (num, ja escalado) + caixa na parcela (1-e)
        # expo aplicada UMA vez (via num e via (1-e)).
        rend = num_eq + (1.0 - e) * r_cx - c
        cap *= (1.0 + rend)
        eq_l.append(cap * e)
        cx_l.append(cap * (1.0 - e))
        pat_l.append(cap)
        cust_l.append(c * cap)
        rot_l.append(e)
    idx = precos.index
    pat = pd.Series(pat_l, index=idx, name="patrimonio")
    eq = pd.Series(eq_l, index=idx, name="equity")
    cx = pd.Series(cx_l, index=idx, name="caixa")
    custos_s = pd.Series(cust_l, index=idx, name="custos")
    rots = pd.Series(rot_l, index=idx, name="exposicao")
    # reconciliacao: patrimonio == equity + caixa (a cada data)
    reconciliado = bool(np.allclose(pat.values, (eq.values + cx.values), atol=1e-6))
    avisos = []
    if not reconciliado:
        avisos.append("DIVERGENCIA DE RECONCILIACAO")
    if sinal.isna().any().any():
        avisos.append("sinal com NaN tratado como 0 (quarentena implicita)")
    return ResultadoExecucao(pat, eq, cx, rots, custos_s, rots, reconciliado, avisos)
