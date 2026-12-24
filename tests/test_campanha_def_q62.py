"""Testes da reexecução QDL-D/E/F/G (V6.2 ETAPA 5 item 14)."""
import os
import pytest

pytestmark = pytest.mark.skipif(not os.path.isdir("storage"), reason="sem dados COTAHIST")


def _cfg():
    from core.execution import ExecucaoConfig
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                         taxa_emolumentos=0.003, slippage=0.001, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def test_qdl_e_rotula_e_calcula_incremental():
    import scripts.campanha_def_q62 as m
    from core.research.dados import carregar_candles_ajustadas
    adj, *_ , = carregar_candles_ajustadas("ITUB4", 2000, 2026)
    m._cache["ITUB4"] = adj
    r = m.qdl_e("ITUB4", 2020, 2020, _cfg())
    assert r is not None
    assert r["estrategia"] == "QDL-E-hibrido_ablao"
    assert "hibrido_AND" in r and "incremental_AND" in r
    assert r["classificacao"] in ("DESCARTADA", "EXPLORATÓRIA")


def test_qdl_f_rotula_ensemble():
    import scripts.campanha_def_q62 as m
    from core.research.dados import carregar_candles_ajustadas
    adj, *_ , = carregar_candles_ajustadas("ITUB4", 2000, 2026)
    m._cache["ITUB4"] = adj
    r = m.qdl_f("ITUB4", 2020, 2020, _cfg())
    assert r is not None
    assert r["estrategia"] == "QDL-F-adaptativo_ensemble"
    assert "ensemble_4_componentes" in r and "h26_volume" in r


def test_qdl_g_rotula_portfolio():
    import scripts.campanha_def_q62 as m
    from core.research.dados import carregar_candles_ajustadas
    for a in ("ITUB4", "PETR4"):
        adj, *_ , = carregar_candles_ajustadas(a, 2000, 2026)
        m._cache[a] = adj
    r = m.qdl_g(("ITUB4", "PETR4"), 2020, 2020, _cfg())
    assert r is not None
    assert r["estrategia"] == "QDL-G-portfolio"
    assert "portfolio_medio" in r and "bh_composto" in r


def test_qdl_d_retorna_correlacao():
    import scripts.campanha_def_q62 as m
    from core.research.dados import carregar_candles_ajustadas
    adj, *_ , = carregar_candles_ajustadas("ITUB4", 2000, 2026)
    m._cache["ITUB4"] = adj
    r = m.qdl_d("ITUB4", 2020, 2020, _cfg())
    assert r is not None
    assert "corr_treino" in r and "classificacao" in r
