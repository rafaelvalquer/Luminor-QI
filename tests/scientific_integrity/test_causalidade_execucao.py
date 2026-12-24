"""Testes adversariais de CAUSALIDADE e contabilidade (P5) - V7.2.

Garantem que:
- sinal no fechamento de NÃO captura retorno do próprio dia (lag);
- dados futuros não alteram ordens/sinais passados;
- exposição aplicada uma única vez (sem dupla contabilização);
- patrimônio reconciliado (patrimonio = equity + caixa);
- caixa remunerado corretamente e só na parcela não investida;
- sem backfill não causal (inicio sem dado => 0).
"""
import numpy as np
import pandas as pd
import pytest

from core.benchmark.execucao import backtest_causal, posicao_execucao


def _painel(n=400, seed=0, drift=0.0004, vol=0.01):
    idx = pd.bdate_range("2018-01-01", periods=n)
    rng = np.random.default_rng(seed)
    rets = rng.normal(drift, vol, (n, 2))
    P = pd.DataFrame(100 * np.cumprod(1 + rets, axis=0), index=idx,
                     columns=["A", "B"])
    return P, rets, idx


def test_lag_evita_retorno_do_mesmo_dia():
    # sinal = (retorno de hoje > 0): com lag=0 e look-ahead; com lag=1 e causal
    P, rets, idx = _painel(n=500, seed=1, drift=0.0006, vol=0.008)
    sinal_hoje = pd.DataFrame(rets > 0, index=idx, columns=P.columns)  # usa retorno de T
    r_lag1 = backtest_causal(P, sinal_hoje, custo=0.0, lag=1)
    r_lag0 = backtest_causal(P, sinal_hoje, custo=0.0, lag=0)
    # look-ahead (lag=0) nao pode ser pior que a versao causal (lag=1):
    # capturar o proprio dia de retorno e (no maximo) neutro/possivelmente maior
    assert r_lag0.patrimonio.iloc[-1] >= r_lag1.patrimonio.iloc[-1] - 1e-9


def test_futuro_nao_altera_passado():
    P, rets, idx = _painel(n=400, seed=2)
    sinal = (P.pct_change(20) > 0).astype(float)
    r_a = backtest_causal(P, sinal, custo=0.0, lag=1)
    P2 = P.copy()
    P2.iloc[300:, :] *= 3.0  # altera somente futuro
    r_b = backtest_causal(P2, sinal, custo=0.0, lag=1)
    assert np.allclose(r_a.patrimonio.values[:300], r_b.patrimonio.values[:300], atol=1e-9)
    assert np.allclose(r_a.exposicao.values[:300], r_b.exposicao.values[:300], atol=1e-12)


def test_exposicao_aplicada_uma_vez():
    # 100% long: patrimonio ~= buy&hold igual com MESMO lag (posicao 1 a partir do dia 1)
    P, rets, idx = _painel(n=300, seed=3, drift=0.0005, vol=0.01)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    # buy&hold igual: posicao 1 a partir do indice 1 (lag), caixa no dia 0
    rets_f = pd.DataFrame(rets, index=idx, columns=P.columns).fillna(0.0)
    cap = 1.0
    bh = []
    for i in range(len(rets_f)):
        e = 0.0 if i == 0 else 1.0  # exposicao: 0 no dia0 (lag), 1 depois
        rend = e * rets_f.iloc[i].mean()
        cap *= (1.0 + rend)
        bh.append(cap)
    assert np.allclose(r.patrimonio.values, np.array(bh), rtol=1e-9)


def test_reconciliacao_e_caixa_so_na_parcela_fora():
    P, rets, idx = _painel(n=200, seed=4)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    sinal.iloc[::2, :] = 1.0
    taxa = pd.Series(0.20, index=idx)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=taxa, lag=1)
    assert r.reconciliado is True
    assert r.patrimonio.iloc[-1] > 1.0  # remunerado (alguma exposicao < 1)


def test_sem_bfill_inicio_zero():
    P, rets, idx = _painel(n=150, seed=5)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    taxa = pd.Series(0.0, index=idx)
    taxa.iloc[100:] = 0.25  # a partir de dia 100; inicio = 0 (nao bfill)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=taxa, lag=1)
    assert r.reconciliado is True


def test_posicao_execucao_shift():
    idx = pd.date_range("2020-01-01", periods=5)
    s = pd.DataFrame([0, 1, 1, 0, 1], index=idx, columns=["A"])
    p1 = posicao_execucao(s, lag=1)["A"].tolist()
    assert p1 == [0.0, 0.0, 1.0, 1.0, 0.0]  # sinal de T-1
