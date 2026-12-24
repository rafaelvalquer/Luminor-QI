"""Testes do benchmark CDI e metricas (ETAPA 2.5/4)."""
import math

import numpy as np
import pandas as pd
import pytest

from core.benchmark.cdi import (fator_diario, curva_cdi, curva_cdi_multi_cenarios,
                            CENARIOS_PADRAO, CenarioCDI)
from core.benchmark.metrics import (retorno_acumulado, cagr, sharpe, sortino,
    max_drawdown, alfa_beta, tracking_error, information_ratio, expected_shortfall,
    omega, ulcer_index, medir_tudo)


def test_fator_diario_unit():
    # 10% a.a. com 252 dias -> fator > 1 e < 1.10 (nao e 0.10 diario)
    f = fator_diario(0.10, 252)
    assert 1.0 < f < 1.10
    assert abs(f ** 252 - 1.10) < 1e-9  # composicao recupera a taxa anual
    # erro comum: usar 0.10 direto como fator diario daria 1.10/dia (absurdo)
    assert f < 1.01


def test_fator_diario_erro():
    with pytest.raises(ValueError):
        fator_diario(0.0, 0)
    with pytest.raises(ValueError):
        fator_diario(-1.5, 252)


def test_curva_cdi_constante_composicao():
    # taxa constante 10% a.a. -> capital composto ~ (1.10)^(anos)
    idx = pd.bdate_range("2020-01-01", periods=252 * 2)
    taxas = pd.Series(0.10, index=idx)
    cap = curva_cdi(taxas, CENARIOS_PADRAO["cdi_bruto_100"], capital_inicial=1.0, dias_ano=252)
    # 2 anos (504 dias) -> ~1.10^2 = 1.21
    assert cap.iloc[-1] == pytest.approx(1.10 ** 2, rel=1e-6)
    # monotonicamente crescente
    assert (cap.diff().dropna() > 0).all()


def test_curva_cdi_cenarios_ordenados():
    idx = pd.bdate_range("2021-01-01", periods=252 * 3)
    taxas = pd.Series(0.12, index=idx)
    df = curva_cdi_multi_cenarios(taxas, dias_ano=252)
    assert {"cdi_90", "cdi_100", "cdi_105", "cdi_110"} <= set(df.columns)
    # 110% > 105% > 100% > 90% no patrimonio final
    assert df["cdi_110"].iloc[-1] > df["cdi_105"].iloc[-1] > df["cdi_100"].iloc[-1] > df["cdi_90"].iloc[-1]


def test_curva_cdi_imposto_reduz():
    idx = pd.bdate_range("2021-01-01", periods=252 * 2)
    taxas = pd.Series(0.15, index=idx)
    bruto = curva_cdi(taxas, CENARIOS_PADRAO["cdi_bruto_100"], dias_ano=252)
    liquido = curva_cdi(taxas, CENARIOS_PADRAO["cdi_liquidado_100"], dias_ano=252)
    assert liquido.iloc[-1] < bruto.iloc[-1]


def test_metricas_acumulado_cagr():
    r = [0.01] * 252  # 252 dias a 1% ao dia -> 1 ano
    total = retorno_acumulado(r)
    assert total == pytest.approx(1.01 ** 252 - 1)
    # com exatamente 1 ano, CAGR = retorno acumulado
    assert cagr(r, 252) == pytest.approx(total, rel=1e-9)


def test_metricas_drawdown():
    eq = [100, 120, 60, 90, 130]
    assert max_drawdown(eq) == pytest.approx(60 / 120 - 1)  # -50% no pico 120
    assert ulcer_index(eq) > 0


def test_alfa_beta_simples():
    rng = np.random.default_rng(0)
    m = rng.normal(0.0005, 0.01, 500)
    # estratategia = 1.2*m + alfa constante (diario)
    r = 1.2 * m + 0.0002
    ab = alfa_beta(r, m, rf=0.0)
    assert ab["beta"] == pytest.approx(1.2, abs=0.05)
    assert ab["alfa"] == pytest.approx(0.0002, abs=0.001)
    assert ab["r2"] > 0.9
    # alfa anualizado = alfa*252
    assert ab["alfa_anualizado"] == pytest.approx(ab["alfa"] * 252, rel=1e-6)


def test_tracking_error_ir():
    rng = np.random.default_rng(1)
    r = rng.normal(0.001, 0.01, 300)
    b = rng.normal(0.0008, 0.01, 300)
    te = tracking_error(r, b)
    ir = information_ratio(r, b)
    assert te > 0
    assert np.isfinite(ir)


def test_expected_shortfall_omega():
    r = np.array([-0.05, -0.02, 0.01, 0.03, 0.04, 0.05])
    es = expected_shortfall(r, 0.95)
    assert es >= 0.02  # perda esperada no cauda
    # positivas: .01+.03+.04+.05 = .13 ; negativas: .05+.02 = .07
    assert omega(r) == pytest.approx(0.13 / 0.07)


from core.benchmark.buyhold import simular_buyhold, BuyHoldConfig
from core.benchmark.ibov import curva_e_metricas, carregar_ibov, FonteIndisponivel


def test_buyhold_constante_sem_proventos():
    # preco constante, sem custo/proventos -> patrimonio constante = capital
    idx = pd.bdate_range("2020-01-01", periods=10)
    precos = pd.DataFrame({"A": [100.0] * 10}, index=idx)
    r = simular_buyhold(precos, BuyHoldConfig(capital_inicial=1_000_000.0))
    assert r["reconciliado"] is True
    assert r["patrimonio"].iloc[-1] == pytest.approx(1_000_000.0, rel=1e-9)
    assert r["retorno_acumulado"] == pytest.approx(0.0, abs=1e-12)


def test_buyhold_com_provento_caixa_vs_reinvest():
    # preco cai/mas provento gera mesmo patrimonio final no total (reinvest ou caixa)
    idx = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06"])
    precos = pd.DataFrame({"A": [100.0, 100.0, 120.0]}, index=idx)
    # provento de 10 por acao no segundo dia
    def prov(data):
        return (10.0, 100.0) if data == idx[1] else None
    caixa = simular_buyhold(precos, BuyHoldConfig(capital_inicial=100_000.0,
        reinvestir_proventos=False, proventos=prov))
    reinvest = simular_buyhold(precos, BuyHoldConfig(capital_inicial=100_000.0,
        reinvestir_proventos=True, proventos=prov))
    assert caixa["reconciliado"] and reinvest["reconciliado"] is True
    # com preco subindo apos o provento, reinvestir gera mais patrimonio que caixa
    # (provento virou acao e aprecicou). Nao devem ser forçados iguais.
    assert reinvest["patrimonio"].iloc[-1] > caixa["patrimonio"].iloc[-1]
    # ambos preservam a contabilidade (reconciliados)
    assert caixa["patrimonio"].iloc[-1] == pytest.approx(130_000.0, rel=1e-9)
    assert reinvest["patrimonio"].iloc[-1] == pytest.approx(132_000.0, rel=1e-9)


def test_buyhold_dupla_contabilizacao_ausente():
    # usar serie de preco + provento em caixa NAO deve somar provento duas vezes
    idx = pd.to_datetime(["2020-01-02", "2020-01-03"])
    precos = pd.DataFrame({"A": [100.0, 100.0]}, index=idx)
    def prov(data):
        return (10.0, 100.0) if data == idx[1] else None
    r = simular_buyhold(precos, BuyHoldConfig(capital_inicial=100_000.0,
        reinvestir_proventos=False, proventos=prov))
    # 1 acao comprada com ~100k: qtd=1000; provento=10*1000=10000 em caixa
    # patrimonio final = 1000*100 + 10000 = 110000 (nao 120000)
    assert r["patrimonio"].iloc[-1] == pytest.approx(110_000.0, rel=1e-9)


from core.benchmark import verificar_serie_cdi


def test_verificar_serie_cdi_bloqueia_placeholder():
    # placeholder ~5% em 2015/2023 -> nao verificado
    idx = pd.to_datetime(["2015-03-02", "2023-03-02", "2023-06-02"])
    s = pd.Series([0.05, 0.05, 0.05], index=idx)
    assert verificar_serie_cdi(s)["verificado"] is False


def test_verificar_serie_cdi_aceita_realista():
    idx = pd.to_datetime(["2015-03-02", "2023-03-02"])
    s = pd.Series([0.14, 0.137], index=idx)
    assert verificar_serie_cdi(s)["verificado"] is True


from core.benchmark import (verificar_serie_cdi, simular_alocacao, PoliticaCaixa,
    fator_caixa_diario, vantagem_esperada, exposicao_desde_vantagem)


def test_alocacao_100_equity_igual_carteira():
    idx = pd.bdate_range("2020-01-01", periods=200)
    precos = pd.DataFrame({"A": np.linspace(100, 200, 200)}, index=idx)
    r = simular_alocacao(precos, capital_inicial=1_000_000.0, exposicao=1.0,
        politica_caixa=PoliticaCaixa("zero", tipo="zero"))
    # 100% equity, caixa zero -> retorno = ganho de preco da carteira (1 ativo)
    assert r["exposicao_media"] == pytest.approx(1.0)
    assert r["retorno_acumulado"] == pytest.approx(200/100 - 1, rel=1e-9)
    # patrimonio = equity + caixa (caixa ~0)
    assert (r["valor_equity"] + r["caixa"] - r["patrimonio"]).abs().max() < 1e-6


def test_alocacao_0_equity_caixa_remunerado():
    idx = pd.bdate_range("2020-01-01", periods=252)
    precos = pd.DataFrame({"A": np.linspace(100, 101, 252)}, index=idx)  # quase plano
    taxa = pd.Series(0.10, index=idx)  # 10% a.a. no caixa
    p0 = PoliticaCaixa("CDI100", tipo="cdi", multiplicador=1.0)
    r = simular_alocacao(precos, capital_inicial=1_000_000.0, exposicao=0.0,
        politica_caixa=p0, taxa_caixa_aa=taxa, dias_ano=252)
    # 100% caixa a 10% a.a. -> ~ (1.10)^(anos) ; 1 ano -> ~1.10
    assert r["exposicao_media"] == pytest.approx(0.0)
    assert r["retorno_acumulado"] == pytest.approx(0.10, rel=0.02)


def test_alocacao_nao_remunera_duplo():
    # com exposicao 1.0, remunerar caixa nao deve mudar o patrimonio (caixa=0)
    idx = pd.bdate_range("2020-01-01", periods=100)
    precos = pd.DataFrame({"A": np.linspace(100, 150, 100)}, index=idx)
    taxa = pd.Series(0.20, index=idx)
    p0 = PoliticaCaixa("CDI100", tipo="cdi", multiplicador=1.0)
    r1 = simular_alocacao(precos, capital_inicial=1_000_000.0, exposicao=1.0,
        politica_caixa=p0, taxa_caixa_aa=taxa)
    r2 = simular_alocacao(precos, capital_inicial=1_000_000.0, exposicao=1.0,
        politica_caixa=PoliticaCaixa("zero", tipo="zero"))
    assert r1["retorno_acumulado"] == pytest.approx(r2["retorno_acumulado"], rel=1e-12)


def test_vantagem_e_exposicao():
    assert vantagem_esperada(0.10, 0.05, 0.01) == pytest.approx(0.04)
    assert vantagem_esperada(0.04, 0.05) < 0  # abaixo do CDI -> vantagem negativa
    assert exposicao_desde_vantagem(0.0, 1.0) == 0.0
    assert exposicao_desde_vantagem(-0.1, 1.0) == 0.0
    assert exposicao_desde_vantagem(0.5, 1.0, max_exposicao=0.75) == pytest.approx(0.5)
    assert exposicao_desde_vantagem(2.0, 1.0, max_exposicao=0.75) == pytest.approx(0.75)


def test_ibov_curva_e_metricas():
    idx = pd.bdate_range("2020-01-01", periods=300)
    rets = pd.Series(0.0005, index=idx)  # retorno constante
    out = curva_e_metricas(rets)
    assert out["retorno_acumulado"] == pytest.approx(1.0005 ** 300 - 1, rel=1e-9)
    assert "curva_patrimonio" in out
    assert out["curva_patrimonio"].iloc[0] == pytest.approx(1.0005)


def test_ibov_sem_fonte_leva_erro():
    with pytest.raises(FonteIndisponivel):
        carregar_ibov()


def test_medir_tudo_completo():
    rng = np.random.default_rng(2)
    r = rng.normal(0.001, 0.012, 500)
    b = rng.normal(0.0008, 0.012, 500)
    m = rng.normal(0.001, 0.015, 500)
    out = medir_tudo(r, benchmark=b, mercados=m, rf=0.0)
    for k in ["retorno_acumulado", "cagr", "volatilidade", "sharpe", "sortino",
              "max_drawdown", "alfa", "beta", "tracking_error", "information_ratio",
              "expected_shortfall_95", "omega"]:
        assert k in out
    assert out["beta"] is not None and np.isfinite(out["beta"])
