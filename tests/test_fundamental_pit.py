"""Testes do Fundamental Point-in-Time Engine (V7 Fase 1).

Fixtures são SINTÉTICAS, claramente rotuladas, apenas para validar a máquina de
estados PIT/indicadores; não são dados reais de companhias.
"""
from datetime import date

import pytest

from core.fundamental.models import Fundamento, VersaoDocumento
from core.fundamental.pit_store import FundamentalPointInTimeStore


def _f(ativo, conta, valor, ref, pub, disp, setor="industriais", versao=1, reap=False):
    return Fundamento(ativo=ativo, conta=conta, valor=valor, periodo="2024Q1",
                      data_referencia=ref, data_publicacao=pub,
                      data_disponibilizacao=disp, setor=setor,
                      versao=VersaoDocumento(versao=versao, is_reapresentacao=reap))


def _store():
    s = FundamentalPointInTimeStore()
    # receita/liquido/ativo/patrimonio/ebitda/divida/liquido op/capex para uma fábrica
    base = date(2024, 3, 31)
    pub = date(2024, 5, 10)
    disp = date(2024, 5, 10)
    s.registrar(
        _f("PETR4", "receita_liquida", 1000, base, pub, disp),
        _f("PETR4", "lucro_liquido", 100, base, pub, disp),
        _f("PETR4", "ativo_total", 5000, base, pub, disp),
        _f("PETR4", "patrimonio_liquido", 2000, base, pub, disp),
        _f("PETR4", "ebitda", 300, base, pub, disp),
        _f("PETR4", "divida_liquida", 1200, base, pub, disp),
        _f("PETR4", "fluxo_caixa_operacional", 400, base, pub, disp),
        _f("PETR4", "capex", 100, base, pub, disp),
        # período anterior para crescimento
        _f("PETR4", "receita_liquida", 800, date(2023, 12, 31), date(2024, 3, 1), date(2024, 3, 1)),
    )
    return s


def test_disponivel_apos_disponibilizacao():
    s = _store()
    ts = date(2024, 5, 9)  # antes da disponibilização (10/05) do 2024Q1
    # o 2024Q1 (ref 2024-03-31) ainda não está disponível; o 2023Q1 (disp 03/01) sim
    h_antes = s.obter_historico_point_in_time("PETR4", "receita_liquida", ts)
    assert all(f.data_referencia != date(2024, 3, 31) for f in h_antes)
    ts2 = date(2024, 5, 10)
    h_depois = s.obter_historico_point_in_time("PETR4", "receita_liquida", ts2)
    assert any(f.data_referencia == date(2024, 3, 31) and f.valor == 1000 for f in h_depois)


def test_divulgacao_futura_nao_altera_passado():
    """Adicionar reapresentação publicada depois não muda o vigente passado."""
    s = _store()
    ts = date(2024, 6, 1)
    vig_antes = s.obter_demonstracao_vigente("PETR4", ts, conta="receita_liquida")
    # reapresentação publicada 2024-08-01 com valor corrigido
    s.registrar(_f("PETR4", "receita_liquida", 1100, date(2024, 3, 31),
                   date(2024, 8, 1), date(2024, 8, 1), versao=2, reap=True))
    vig_depois = s.obter_demonstracao_vigente("PETR4", ts, conta="receita_liquida")
    # no passado (06/01) a reapresentação ainda não estava disponível
    assert vig_antes[0].valor == 1000
    assert vig_depois[0].valor == 1000
    # a reapresentação só é vigente a partir de 01/09/2024
    vig_set = s.obter_demonstracao_vigente("PETR4", date(2024, 9, 1), conta="receita_liquida")
    assert vig_set[0].valor == 1100
    # histórico PIT inclui as versões disponíveis até 09/2024 (inclui 2023Q1)
    hist = s.obter_historico_point_in_time("PETR4", "receita_liquida", date(2024, 9, 1))
    assert len(hist) == 3
    assert any(f.versao.is_reapresentacao and f.valor == 1100 for f in hist)


def test_quarentena_sem_procedencia():
    s = FundamentalPointInTimeStore()
    s.registrar(Fundamento(ativo="X", conta="receita_liquida", valor=1.0,
                           data_referencia=date(2024, 3, 31)))  # sem publicação/disponibilização
    assert s.quarentena() != []
    assert s.obter_fundamentos_disponiveis("X", date(2024, 12, 31)) == []


def test_indicadores_setor_aware():
    s = _store()
    inds = s.indicadores_em("PETR4", date(2024, 12, 31))
    assert inds.get("margem_liquida") == pytest.approx(100 / 1000)
    assert inds.get("roe") == pytest.approx(100 / 2000)
    assert "divida_liquida_ebitda" in inds
    # banco não deve ter dívida líquida/EBITDA industrial
    s.registrar(_f("BBAS3", "receita_liquida", 1000, date(2024, 3, 31), date(2024, 5, 10), date(2024, 5, 10),
                   setor="bancos"),
                _f("BBAS3", "lucro_liquido", 50, date(2024, 3, 31), date(2024, 5, 10), date(2024, 5, 10),
                   setor="bancos"),
                _f("BBAS3", "patrimonio_liquido", 2000, date(2024, 3, 31), date(2024, 5, 10), date(2024, 5, 10),
                   setor="bancos"),
                _f("BBAS3", "ativo_total", 5000, date(2024, 3, 31), date(2024, 5, 10), date(2024, 5, 10),
                   setor="bancos"))
    inds_b = s.indicadores_em("BBAS3", date(2024, 12, 31))
    assert "roe" in inds_b
    assert "divida_liquida_ebitda" not in inds_b
    assert "margem_liquida" not in inds_b  # não é indicador padrão de banco no nosso mapa


def test_crescimento_receita():
    s = _store()
    inds = s.indicadores_em("PETR4", date(2024, 12, 31))
    assert inds.get("crescimento_receita") == pytest.approx(1000 / 800 - 1)
