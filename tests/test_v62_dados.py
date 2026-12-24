"""Testes de integridade de dados e ajuste de eventos corporativos (V6.2 ETAPA 1)."""
import os
import pytest

os.environ.setdefault("PYTHONPATH", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.research.dados import carregar_candles, carregar_candles_ajustadas, serie_ohlc
from core.research.ajustes import (
    detectar_eventos, ajustar_serie, integridade, serie_retorno_total,
    classificar_eventos,
)


def _has_data():
    return bool(os.path.isdir("storage") and any(f.startswith("cotahist") and f.endswith(".csv") for f in os.listdir("storage")))


pytestmark = pytest.mark.skipif(not _has_data(), reason="dados COTAHIST ausentes")


def test_volume_financeiro_e_voltot_nao_preofv():
    """ETAPA 1 item 4: volume financeiro = valor total negociado (voltot), não preço de oferta."""
    import duckdb
    con = duckdb.connect()
    pat = "storage/*COTAHIST*.csv"
    row = con.execute(
        f"""SELECT voltot, preofv FROM read_csv_auto('{pat}', header=true, all_varchar=true,
            ignore_errors=true, null_padding=true)
            WHERE upper(codneg)='PETR4' AND data_pregao='2000-06-21' LIMIT 1"""
    ).fetchone()
    con.close()
    assert row is not None
    voltot, preofv = float(row[0]), float(row[1])
    candles = carregar_candles("PETR4", 2000, 2000)
    alvo = [c for c in candles if str(c.data) == "2000-06-21"]
    assert alvo, "PETR4 2000-06-21 não encontrado"
    c = alvo[0]
    assert c.volume_financeiro == pytest.approx(voltot, rel=1e-9)
    assert c.volume_financeiro != pytest.approx(preofv) or preofv == voltot


def test_pn_incluido_petr4_sapr4():
    """ETAPA 1: tickers PN (PETR4/SAPR4) não podem ser excluídos do fallback CSV."""
    assert len(carregar_candles("PETR4", 2000, 2000)) > 0
    assert len(carregar_candles("SAPR4", 2002, 2002)) > 0


def test_deteccao_desdobramentos_conhecidos():
    """Desdobramentos reais são detectados com fator limpo."""
    evs = detectar_eventos(carregar_candles("PETR4", 2000, 2026))
    datas = {e.data_ex.isoformat(): e for e in evs}
    assert "2000-06-23" in datas and datas["2000-06-23"].fator == 10.0
    assert "2005-09-01" in datas and datas["2005-09-01"].fator == 4.0

    evs_w = detectar_eventos(carregar_candles("WEGE3", 2004, 2026))
    datas_w = {e.data_ex.isoformat(): e for e in evs_w}
    assert "2015-04-01" in datas_w and datas_w["2015-04-01"].fator == 2.0
    assert "2021-04-28" in datas_w and datas_w["2021-04-28"].fator == 2.0
    # movimento ilíquido de 2007 não deve ser tratado como grupamento
    assert "2007-01-16" not in datas_w


def test_ajuste_retrospectivo_continuo():
    """Após ajuste, o salto do desdobramento desaparece (pre e ex ajustados próximos)."""
    adj, bruto, evs, man = carregar_candles_ajustadas("PETR4", 2000, 2026)
    assert len(adj) == len(bruto)
    # preço bruto não é mutado
    d = next(c for c in bruto if str(c.data) == "2000-06-21")
    assert d.fechamento == 515.0
    # no ajustado, 2000-06-21 e 2000-06-23 próximos (mesmo nível)
    a = {str(c.data): c.fechamento for c in adj}
    assert abs(a["2000-06-21"] - a["2000-06-23"]) / a["2000-06-23"] < 0.02


def test_ajuste_nao_remove_quedas_reais():
    """Queda real (crash) não é ajustada; só descontinuidades de fator limpo."""
    adj, _, evs, _ = carregar_candles_ajustadas("PETR4", 2000, 2026)
    datas = {e.data_ex.isoformat() for e in evs}
    assert "2020-03-09" not in datas  # crash de 2020 não é desdobramento
    # max |ret| ajustado bem menor que o bruto no evento de 2000
    def maxret(cs):
        m = 0
        for a, b in zip(cs, cs[1:]):
            if a.fechamento > 0 and b.fechamento > 0:
                m = max(m, abs(b.fechamento / a.fechamento - 1))
        return m
    raw = carregar_candles("PETR4", 2000, 2026)
    assert maxret(adj) < maxret(raw)


def test_integridade_real_sem_corruptos():
    """Ativos reais não devem ter duplicatas/OHLC inválido/preço não positivo."""
    for t, a, b in (("PETR4", 2000, 2026), ("SAPR4", 2002, 2026), ("WEGE3", 2004, 2026)):
        ing = integridade(carregar_candles(t, a, b), t)
        assert ing.duplicados == 0
        assert ing.ohlc_invalidos == 0
        assert ing.precos_nao_positivos == 0


def test_serie_retorno_total_com_provento():
    """Retorno total inclui provento uma vez: (P_t + D - P_{t-1})/P_{t-1}."""
    precos = [("2020-01-01", 100.0), ("2020-01-02", 100.0)]
    prov = [("2020-01-02", 2.0)]
    rt = serie_retorno_total(precos, prov)
    assert rt[0][1] == 0.0
    assert rt[1][1] == pytest.approx((100.0 + 2.0 - 100.0) / 100.0)


def test_serie_retorno_total_sem_proventos():
    """Sem proventos, retorno de preço (não inventa provento)."""
    precos = [("2020-01-01", 100.0), ("2020-01-02", 110.0)]
    rt = serie_retorno_total(precos, None)
    assert rt[1][1] == pytest.approx(0.10)


def test_classificacao_quarentena_iliquid():
    """Evento sem evidência (iliquido) vai para quarentena, não é ajustado."""
    conf, quarent = classificar_eventos(carregar_candles("WEGE3", 2004, 2026))
    datas = {e.data_ex.isoformat() for e in conf}
    assert "2015-04-01" in datas
    # 2007-01-16 não está confirmado
    assert "2007-01-16" not in datas
