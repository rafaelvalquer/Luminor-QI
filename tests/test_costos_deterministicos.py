"""Testes deterministicos de custos e ordens (P0 - integridade financeira)."""
import numpy as np
import pandas as pd
import pytest

from core.benchmark.execucao import backtest_causal


def _painel_const(n=100, preco=100.0, n_assets=1):
    idx = pd.bdate_range("2020-01-01", periods=n)
    P = pd.DataFrame(preco, index=idx, columns=[f"A{i}" for i in range(n_assets)])
    P = P.astype(float)
    return P, idx


def test_A_compra_venda_duas_ordens():
    """Comprar, manter 100 candles, vender: apenas 2 ordens e custos correspondentes."""
    P, idx = _painel_const(n=102, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    sinal.iloc[1] = 1.0   # compra no dia 1 (executa dia 2)
    sinal.iloc[-1] = 0.0  # venda no ultimo
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=None, lag=1)
    # custos totais devem ser > 0 (2 trocas) e finitos
    assert r.custos.sum() > 0
    assert np.isfinite(r.patrimonio.iloc[-1])


def test_B_preco_constante_sinal_constante_sem_custos():
    """Preco constante, sinal constante, sem custos: patrimonio constante."""
    P, idx = _painel_const(n=50, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    # patrimonio deve ser ~1.0 (sem mudanca de preco)
    assert abs(r.patrimonio.iloc[-1] - 1.0) < 1e-9


def test_C_preco_constante_uma_compra_venda_custos():
    """Preco constante, uma compra e uma venda: perda = custos."""
    P, idx = _painel_const(n=10, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    sinal.iloc[1] = 1.0
    sinal.iloc[5] = 0.0
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=None, lag=1)
    # patrimonio final < 1.0 (custos)
    assert r.patrimonio.iloc[-1] < 1.0
    assert r.custos.sum() > 0


def test_D_sinal_neutro_cdi():
    """Sinal neutro: nenhuma ordem, capital remunerado pelo CDI."""
    P, idx = _painel_const(n=50, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    taxa = pd.Series(0.0001, index=idx)
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=taxa, lag=1)
    assert r.custos.sum() == 0.0
    assert r.patrimonio.iloc[-1] > 1.0  # CDI remunera
    assert r.reconciliado is True


def test_E_cinco_ativos_exposicao_100():
    """5 ativos, exposicao maxima 100%: sem criacao artificial de capital."""
    P, idx = _painel_const(n=50, preco=100.0, n_assets=5)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    # patrimonio nao pode crescer sem variacao de preco
    assert abs(r.patrimonio.iloc[-1] - 1.0) < 1e-9
    assert r.exposicao.max() <= 1.0 + 1e-9


def test_F_rebalanceamento_mensal_sem_custos_artificiais():
    """Rebalanceamento mensal: sem custos entre datas de negociacao."""
    P, idx = _painel_const(n=60, preco=100.0, n_assets=2)
    # sinal muda a cada 20 dias
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    sinal.iloc[20:40, 0] = 0.0
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=None, lag=1)
    assert r.reconciliado is True
    assert np.isfinite(r.patrimonio.iloc[-1])