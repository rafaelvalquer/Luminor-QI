"""Testes de INTEGRIDADE de benchmarks/alfa-beta/contabilidade (P5) - V7.2.

- alfa/beta em series sinteticas conhecidas (beta, alfa, R2, alfa anualizado).
- Nao aplicar pct_change a retornos (teste de que alfa_beta recebe retornos, e
  que resultados sao estaveis/ corretos para retornos conhecidos).
- backtest_causal: exposicao 1x (ja testado em test_causalidade), reconciliacao
  COM custos (patrimonio = equity + caixa, custos descontados), sem capital criado.
- CDI composto (fator diario) nao tratar anual como diario.
"""
import numpy as np
import pandas as pd
import pytest

from core.benchmark.metrics import alfa_beta, medir_tudo, tracking_error, information_ratio
from core.benchmark.execucao import backtest_causal
from core.benchmark.cdi import fator_diario, curva_cdi, CENARIOS_PADRAO


def test_alfa_beta_sintetico_conhecido():
    rng = np.random.default_rng(0)
    n = 2000
    m = rng.normal(0, 0.01, n)
    alfa_dia, beta = 0.0005, 1.3
    r = alfa_dia + beta * m + rng.normal(0, 0.002, n)
    ab = alfa_beta(r, m, rf=0.0)
    assert ab["beta"] == pytest.approx(beta, abs=0.05)
    assert ab["alfa"] == pytest.approx(alfa_dia, abs=0.001)
    assert ab["r2"] > 0.9
    # alfa anualizado = alfa_periodo * 252 (aproximacao)
    assert ab["alfa_anualizado"] == pytest.approx(ab["alfa"] * 252, rel=1e-6)


def test_alfa_beta_nao_aplicar_pct_change_duplo():
    # Se passarmos PRECO (nao retorno) por engano, beta/alfa sao erros; o contrato
    # e receber RETORNOS. Testamos que com retornos gaussianos independentes,
    # beta ~ 0 e alfa ~ media (esperado estatistico).
    rng = np.random.default_rng(1)
    n = 5000
    r = rng.normal(0.0002, 0.01, n)
    m = rng.normal(0.0002, 0.01, n)  # independente
    ab = alfa_beta(r, m, rf=0.0)
    assert abs(ab["beta"]) < 0.15  # independentes -> beta ~ 0
    # alfa ~ media diária
    assert ab["alfa"] == pytest.approx(np.mean(r), abs=0.001)


def test_te_ir_conhecidos():
    # TE = desvio do excesso; IR = media/desvio do excesso.
    # com excesso ruido zero-media -> TE>0, IR~0; com excesso constante -> TE=0 (IR indefinido)
    rng = np.random.default_rng(2)
    n = 1000
    b = rng.normal(0, 0.01, n)
    ruido = rng.normal(0, 0.002, n)
    r = b + ruido
    assert tracking_error(r, b) == pytest.approx(np.std(ruido, ddof=1) * np.sqrt(252), rel=1e-6)
    # IR zero-alfa (ruido zero-media) deve ser bem menor que IR de alfa alto
    ir_zero = abs(information_ratio(r, b))
    r_alta = b + 0.0010 + ruido  # alfa ~0.10%/dia
    ir_alta = abs(information_ratio(r_alta, b))
    assert ir_alta > ir_zero * 3  # alfa aumenta o IR
    # excesso constante: TE ~ 0 e IR grande/indefinido (documentar comportamento)
    r2 = b + 0.0001
    assert tracking_error(r2, b) < 1e-15
    assert abs(information_ratio(r2, b)) > 1.0  # TE~0, media>0 -> IR alto/indef


def test_backtest_causal_reconciliado_com_custos():
    idx = pd.bdate_range("2020-01-01", periods=300)
    rng = np.random.default_rng(3)
    rets = rng.normal(0.0004, 0.01, (300, 2))
    P = pd.DataFrame(100 * np.cumprod(1 + rets, axis=0), index=idx, columns=["A", "B"])
    sinal = pd.DataFrame(1.0, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.002, taxa_caixa_aa=None, lag=1)
    assert r.reconciliado is True
    # custos descontados: patrimonio final < buy&hold sem custo (mesmo exposicao)
    r0 = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    assert r.patrimonio.iloc[-1] < r0.patrimonio.iloc[-1]
    # sem capital criado: caixa+equity == patrimonio (ja garantido por reconciliado)
    assert np.allclose(r.patrimonio.values, (r.equity.values + r.caixa.values), atol=1e-6)


def test_backtest_causal_exposicao_parcial_sem_dobra():
    # exposicao 0.5 via sinal 0.5: retorno ~= 0.5*média (sem dobrar)
    idx = pd.bdate_range("2020-01-01", periods=200)
    rets = np.random.default_rng(4).normal(0.001, 0.01, (200, 2))
    P = pd.DataFrame(100 * np.cumprod(1 + rets, axis=0), index=idx, columns=["A", "B"])
    sinal = pd.DataFrame(0.5, index=idx, columns=P.columns)
    r = backtest_causal(P, sinal, custo=0.0, taxa_caixa_aa=None, lag=1)
    # comparar RETORNOS DIARIOS (robusto a ordem de acumulacao): devem ser 0.5*média
    rec = r.patrimonio.pct_change().iloc[2:]
    esperado = 0.5 * pd.DataFrame(rets, index=idx, columns=P.columns).mean(axis=1).iloc[2:]
    assert np.allclose(rec.values, esperado.values, rtol=1e-9, atol=1e-12)


def test_cdi_nao_trat_anual_como_diario():
    # 10% a.a. -> fator diario pequeno, nao 1.10
    f = fator_diario(0.10, 252)
    assert f < 1.01
    assert abs(f ** 252 - 1.10) < 1e-9


def test_detecta_eventos_possiveis():
    from core.corporate_actions.pipeline import detectar_possiveis_eventos
    idx = pd.bdate_range("2020-01-01", periods=10)
    P = pd.DataFrame({"A": [100]*9 + [20], "B": [50]*10}, index=idx)  # A cai 80% no dia 10
    det = detectar_possiveis_eventos(P, limiar=0.40)
    assert len(det) >= 1
    assert (det["ativo"] == "A").any()
    assert (det["retorno"] < -0.4).any()
