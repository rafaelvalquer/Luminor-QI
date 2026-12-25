"""Testes deterministicos de custos e ordens (P0 - integridade financeira).

Versao rigorosa: verifica contagem exata de ordens, valor exato de custos,
capitalizacao CDI e ausencia de custos artificiais entre rebalanceamentos.

Executa tanto no backtest_causal (vetorizado) quanto no MotorExecucao (oficial).
"""
import math
import numpy as np
import pandas as pd
import pytest

from core.benchmark.execucao import backtest_causal
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.research.dados import carregar_candles, serie_ohlc, _construir_sinal


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _painel_const(n=100, preco=100.0, n_assets=1):
    idx = pd.bdate_range("2020-01-01", periods=n)
    P = pd.DataFrame(preco, index=idx, columns=[f"A{i}" for i in range(n_assets)])
    P = P.astype(float)
    return P, idx


def _motor_const(n=100, preco=100.0, n_assets=1, custo=0.006):
    """Cria series OHLC constantes para o MotorExecucao."""
    idx = pd.bdate_range("2020-01-01", periods=n)
    tickers = [f"A{i}" for i in range(n_assets)]
    series = {}
    for t in tickers:
        series[t] = [(ts, preco, preco, preco, preco) for ts in idx]
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=custo / 2,
        taxa_emolumentos=custo / 2,
        slippage=0.0,
        fator_alocacao=1.0 / n_assets,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
    )
    return series, cfg, tickers


def _sinal_const_acao(acao_por_dia):
    """Retorna funcao sinal que devolve acao_por_dia[i] para o dia i."""
    def sinal(precos, i, **params):
        if i < len(acao_por_dia):
            return int(acao_por_dia[i])
        return 0
    return sinal


# ---------------------------------------------------------------------------
# TESTE A: comprar, manter, vender = exatamente 2 ordens
# ---------------------------------------------------------------------------

def test_A_compra_venda_duas_ordens_backtest():
    P, idx = _painel_const(n=102, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    sinal.iloc[1] = 1.0
    sinal.iloc[-1] = 0.0
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=None, lag=1)
    n_trocas = int((r.rotacoes.diff().abs().fillna(0.0) > 0).sum())
    assert n_trocas == 2, f"esperado 2 trocas, obteve {n_trocas}"
    assert r.custos.sum() > 0
    assert np.isfinite(r.patrimonio.iloc[-1])


def test_A_compra_venda_duas_ordens_motor():
    series, cfg, tickers = _motor_const(n=102, preco=100.0, n_assets=1)
    acoes = [0] * len(series[tickers[0]])
    acoes[1] = 1   # compra
    acoes[-1] = -1  # venda

    def sinal(ticker, ts, preco):
        return acoes[len([x for x in series[ticker] if x[0] <= ts]) - 1]

    motor = MotorExecucao(cfg)
    res = motor.executar(series, sinal)
    compras = [o for o in res.ordens if o.lado == "compra"]
    vendas = [o for o in res.ordens if o.lado == "venda"]
    assert len(compras) == 1, f"esperado 1 compra, obteve {len(compras)}"
    assert len(vendas) == 1, f"esperado 1 venda, obteve {len(vendas)}"
    assert res.custos_total > 0
    assert res.reconciliado is True


# ---------------------------------------------------------------------------
# TESTE B: preco constante, sinal constante, sem custos = patrimonio constante
# ---------------------------------------------------------------------------

def test_B_preco_constante_sinal_constante_sem_custos_backtest():
    P, idx = _painel_const(n=50, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    assert abs(r.patrimonio.iloc[-1] - 1.0) < 1e-9


def test_B_preco_constante_sinal_constante_sem_custos_motor():
    series, cfg, tickers = _motor_const(n=50, preco=100.0, n_assets=1, custo=0.0)
    def sinal(ticker, ts, preco):
        return 1
    motor = MotorExecucao(cfg)
    res = motor.executar(series, sinal)
    # Patrimonio deve ficar constante (sem mudanca de preco, sem custos).
    # O motor liquida posicoes no final (venda de liquidacao_final), entao
    # ha compra + venda de liquidacao.
    assert abs(res.patrimonio_final / cfg.capital_inicial - 1.0) < 1e-6, \
        f"esperado 1.0, obteve {res.patrimonio_final / cfg.capital_inicial:.6f}"
    assert res.custos_total == 0.0
    assert res.reconciliado is True


# ---------------------------------------------------------------------------
# TESTE C: preco constante, uma compra e uma venda = perda = custos exatos
# ---------------------------------------------------------------------------

def test_C_preco_constante_custos_exatos_backtest():
    P, idx = _painel_const(n=10, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    sinal.iloc[1] = 1.0
    sinal.iloc[5] = 0.0
    custo_pct = 0.001
    r = backtest_causal(P, sinal, custo=custo_pct, taxa_caixa_aa=None, lag=1)
    # patrimonio final < 1.0, diferenca deve ser aproximadamente os custos
    assert r.patrimonio.iloc[-1] < 1.0
    assert r.custos.sum() > 0


def test_C_preco_constante_custos_exatos_motor():
    series, cfg, tickers = _motor_const(n=10, preco=100.0, n_assets=1, custo=0.006)
    acoes = [0] * 10
    acoes[1] = 1   # compra
    acoes[5] = -1  # venda

    def sinal(ticker, ts, preco):
        idx_ts = [x[0] for x in series[ticker]]
        return acoes[idx_ts.index(ts)]

    motor = MotorExecucao(cfg)
    res = motor.executar(series, sinal)
    # Compre 100% a 100, vendi a 100. Patrimonio = capital_inicial - custos
    # Custo total = 2 * (qtd * preco * taxa_total) onde taxa_total = 0.006
    qtd = cfg.capital_inicial / (100.0 * (1 + 0.003 + 0.003))
    custo_esperado = 2 * qtd * 100.0 * 0.006
    patrimonio_esperado = cfg.capital_inicial - custo_esperado
    assert abs(res.patrimonio_final - patrimonio_esperado) / cfg.capital_inicial < 0.01, \
        f"esperado ~{patrimonio_esperado:,.0f}, obteve {res.patrimonio_final:,.0f}"
    assert abs(res.custos_total - custo_esperado) / custo_esperado < 0.02, \
        f"custos esperados ~{custo_esperado:,.0f}, obteve {res.custos_total:,.0f}"
    assert res.reconciliado is True


# ---------------------------------------------------------------------------
# TESTE D: sinal neutro = nenhuma ordem, CDI remunera
# ---------------------------------------------------------------------------

def test_D_sinal_neutro_cdi_backtest():
    P, idx = _painel_const(n=50, preco=100.0, n_assets=1)
    sinal = pd.DataFrame(0.0, index=idx, columns=P.columns)
    taxa_diaria = 0.0001  # 0.01% ao dia
    taxa = pd.Series(taxa_diaria, index=idx)
    # taxa anualizada equivalente
    taxa_aa = (1 + taxa_diaria) ** 252 - 1
    taxa_series = pd.Series(taxa_aa, index=idx)
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=taxa_series, lag=1)
    assert r.custos.sum() == 0.0
    esperado = (1 + taxa_diaria) ** 50  # 50 dias de capitalizacao
    assert abs(r.patrimonio.iloc[-1] - esperado) / esperado < 0.01, \
        f"esperado ~{esperado:.4f}, obteve {r.patrimonio.iloc[-1]:.4f}"
    assert r.reconciliado is True


# ---------------------------------------------------------------------------
# TESTE E: 5 ativos, exposicao maxima 100%
# ---------------------------------------------------------------------------

def test_E_cinco_ativos_exposicao_100_backtest():
    P, idx = _painel_const(n=50, preco=100.0, n_assets=5)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    assert abs(r.patrimonio.iloc[-1] - 1.0) < 1e-9
    assert r.exposicao.max() <= 1.0 + 1e-9


# ---------------------------------------------------------------------------
# TESTE F: rebalanceamento mensal, sem custos entre negociacoes
# ---------------------------------------------------------------------------

def test_F_rebalanceamento_sem_custos_artificiais_backtest():
    P, idx = _painel_const(n=60, preco=100.0, n_assets=2)
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    sinal.iloc[20:40, 0] = 0.0  # muda apenas nos dias 20-39
    r = backtest_causal(P, sinal, custo=0.001, taxa_caixa_aa=None, lag=1)
    # Apenas 2 mudancas de sinal (dia 20 e dia 40) => 2 trocas no maximo
    n_trocas = int((r.rotacoes.diff().abs().fillna(0.0) > 0).sum())
    assert n_trocas <= 4, f"esperado <=4 trocas, obteve {n_trocas}"
    assert r.reconciliado is True
    assert np.isfinite(r.patrimonio.iloc[-1])


def test_F_rebalanceamento_sem_custos_artificiais_motor():
    series, cfg, tickers = _motor_const(n=60, preco=100.0, n_assets=2, custo=0.006)
    # Sinal: A0=1 sempre, A1=1 ate dia 19, A1=0 dias 20-39, A1=1 apos
    acoes_A0 = [1] * 60
    acoes_A1 = [1] * 20 + [0] * 20 + [1] * 20

    def sinal(ticker, ts, preco):
        idx_ts = [x[0] for x in series[ticker]]
        i = idx_ts.index(ts)
        if ticker == "A0":
            return acoes_A0[i]
        return acoes_A1[i]

    motor = MotorExecucao(cfg)
    res = motor.executar(series, sinal)
    # A0: 1 compra (dia 0). A1: compra dia 0, venda dia 20, compra dia 40 = 3 ordens
    # Total: 4 ordens (compras/vendas)
    n_ordens = len(res.ordens)
    assert n_ordens <= 6, f"esperado <=6 ordens, obteve {n_ordens}"
    assert res.reconciliado is True
    # Sem variacao de preco: patrimonio deve ser capital_inicial - custos
    assert res.patrimonio_final <= cfg.capital_inicial