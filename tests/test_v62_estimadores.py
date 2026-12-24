"""Testes de estimadores e Buy & Hold (V6.2 ETAPAS 3/4)."""
import numpy as np
import pytest

from core.research.estatistica import hurst_exponent_agregado, hurst_exponent
from core.research.dados import buy_and_hold, carregar_candles, Candle
from core.execution import ExecucaoConfig


def test_hurst_agregado_sinaliza_persistente_vs_antipersistente():
    rng = np.random.default_rng(7)
    n = 3000
    def sim(phi):
        e = rng.standard_normal(n); x = np.empty(n); x[0] = e[0]
        for t in range(1, n): x[t] = phi * x[t-1] + e[t]
        return x
    white = rng.standard_normal(n)
    pers = sim(0.9)
    anti = sim(-0.7)
    assert 0.4 < hurst_exponent_agregado(white) < 0.6
    assert hurst_exponent_agregado(pers) > 0.6
    assert hurst_exponent_agregado(anti) < 0.5
    # legado é viciado (documentado), mas deve estar em [0,1]
    assert 0.0 <= hurst_exponent(white) <= 1.0


def test_buy_and_hold_exposicao_total_e_reconcilia():
    """B&H via motor: exposição ~1, reconcilia, e difere do falso preço final/inicial por custos."""
    from datetime import date, timedelta
    # série com subida e um desdobramento simulado não aqui; uso OHLC simples
    n = 80
    prices = [100 * (1.001 ** i) for i in range(n)]
    candles = [Candle(date(2020, 1, 1) + timedelta(days=i), p, p * 1.01, p * 0.99, p)
               for i, p in enumerate(prices)]
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                         taxa_emolumentos=0.003, slippage=0.001,
                         fator_alocacao=1.0, stop_pct=0.0, alvo_pct=0.0)
    m = buy_and_hold(candles, cfg)
    assert m["reconciliado"] == 1.0
    assert m["exposicao_media"] == pytest.approx(1.0, abs=0.03)
    assert m["turnover"] == pytest.approx(2.0, abs=0.15)  # compra + liquidação (± slippage)
    # retorno deve ser próximo do retorno de preço menos custos (não igual a P_final/P_init-1 exato)
    preco_ret = prices[-1] / prices[0] - 1
    assert m["retorno_liq"] < preco_ret
    assert m["retorno_liq"] > preco_ret - 0.02


def test_buy_and_hold_ajustado_vs_bruto_desdobramento():
    """Com desdobramento detectado, B&H ajustado evita o falso -50%."""
    pytest.importorskip("duckdb")
    import os
    if not os.path.isdir("storage"):
        pytest.skip("sem dados COTAHIST")
    from core.research.dados import carregar_candles_ajustadas
    adj, raw, evs, _ = carregar_candles_ajustadas("WEGE3", 2010, 2026)
    assert len(evs) >= 2
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                         taxa_emolumentos=0.003, slippage=0.001,
                         fator_alocacao=1.0, stop_pct=0.0, alvo_pct=0.0)
    bh_adj = buy_and_hold(adj, cfg)
    bh_raw = buy_and_hold(raw, cfg)
    # ajustado deve ser significativamente maior (elimina quedas falsas de split)
    assert bh_adj["retorno_liq"] > bh_raw["retorno_liq"]
