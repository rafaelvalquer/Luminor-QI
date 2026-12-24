"""Testes deterministicos do pipeline de eventos corporativos (ETAPA 1).

Prova preservacao de patrimonio em desdobramento/grupamento/bonus e ausencia de
dupla contabilizacao de proventos na serie de retorno total.
"""
import pandas as pd
import pytest

from core.corporate_actions.pipeline import (Evento, construir_series, ajustar_capital,
    retorno_total, eventos_validos)


def _painel(datas, precos, volumes=None):
    idx = pd.to_datetime(datas)
    p = pd.DataFrame(precos, index=idx, columns=["A"])
    v = pd.DataFrame(volumes, index=idx, columns=["A"]) if volumes is not None else None
    return p, v


def test_desdobramento_2_1_preserva_patrimonio():
    # serie ORIGINAL bruta e continua 10 (nao ajustada); o ajuste aplica /2 a partir do ex
    datas = ["2020-01-02", "2020-01-03", "2020-01-06"]
    precos = [[10.0], [10.0], [10.0]]
    p, v = _painel(datas, precos, volumes=[1000, 1000, 1000])
    ev = [Evento(tipo="desdobramento", data_ex="2020-01-06", fator_acoes=2.0,
              fator_preco=0.5, validado=True, fonte="teste")]
    adj, vadj, regs = ajustar_capital(p, v, ev)
    # a partir do ex-date, preco/2 e volume*2; valor preco*volume preservado
    assert adj.loc["2020-01-02", "A"] == pytest.approx(10.0)  # antes do ex: inalterado
    assert adj.loc["2020-01-06", "A"] == pytest.approx(5.0)
    assert vadj.loc["2020-01-06", "A"] == pytest.approx(2000.0)
    # preservacao de valor no ex-date
    valor_antes = 10.0 * 1000
    valor_depois = adj.loc["2020-01-06", "A"] * vadj.loc["2020-01-06", "A"]
    assert valor_depois == pytest.approx(valor_antes, rel=1e-9)
    assert any(r["acao"] == "aplicado" for r in regs)


def test_grupamento_1_para_5():
    # grupamento 1->5: preco *5, acoes /5 (fator_acoes 0.2)
    datas = ["2020-01-02", "2020-01-03"]
    precos = [[100.0], [100.0]]
    p, v = _painel(datas, precos, volumes=[500, 500])
    ev = [Evento(tipo="grupamento", data_ex="2020-01-03", fator_acoes=0.2,
              fator_preco=5.0, validado=True, fonte="teste")]
    adj, vadj, _ = ajustar_capital(p, v, ev)
    assert adj.loc["2020-01-03", "A"] == pytest.approx(500.0)
    assert vadj.loc["2020-01-03", "A"] == pytest.approx(100.0)
    # preco*volume preservado: 100*500 = 50000; 500*100 = 50000
    assert adj.loc["2020-01-03", "A"] * vadj.loc["2020-01-03", "A"] == pytest.approx(50000.0)


def test_bonificacao_preserva():
    # bonificacao 10% (10 ações novas a cada 100): fator_acoes=1.1, preco/1.1
    datas = ["2020-01-02", "2020-01-03"]
    precos = [[50.0], [50.0]]
    p, v = _painel(datas, precos, volumes=[1000, 1000])
    ev = [Evento(tipo="bonificacao", data_ex="2020-01-03", fator_acoes=1.1,
              fator_preco=1/1.1, validado=True, fonte="teste")]
    adj, vadj, _ = ajustar_capital(p, v, ev)
    assert vadj.loc["2020-01-03", "A"] == pytest.approx(1100.0)
    assert adj.loc["2020-01-03", "A"] == pytest.approx(50/1.1)
    assert adj.loc["2020-01-03", "A"] * vadj.loc["2020-01-03", "A"] == pytest.approx(50*1000)


def test_provento_retorno_total_sem_dupla_contabilizacao():
    # preco constante 10 + provento 1 por acao no ex-date: retorno total deve
    # incluir o provento uma vez; serie ajustada NAO inclui.
    datas = ["2020-01-02", "2020-01-03", "2020-01-06"]
    precos = [[10.0], [10.0], [10.0]]
    p, v = _painel(datas, precos, volumes=[1000, 1000, 1000])
    ev = [Evento(tipo="provento", data_ex="2020-01-03", provento_por_acao=1.0,
              validado=True, fonte="teste")]
    adj, _, _ = ajustar_capital(p, v, ev)
    # ajustado: precos inalterados (provento nao ajusta preco de capital)
    assert adj.loc["2020-01-03", "A"] == pytest.approx(10.0)
    rt = retorno_total(adj, ev)
    # no ex-date, retorno total inclui 1/10 = 10% de provento
    assert rt.loc["2020-01-03", "A"] == pytest.approx(0.10, rel=1e-9)
    # e nao ha dupla contabilizacao: o retorno do preco (0) + provento (0.10)
    assert rt.loc["2020-01-03", "A"] == pytest.approx(0.10, rel=1e-9)


def test_quarentena_nao_aplica():
    datas = ["2020-01-02", "2020-01-03"]
    p, v = _painel(datas, [[10.0], [10.0]], [1000, 1000])
    ev = [Evento(tipo="desdobramento", data_ex="2020-01-03", fator_acoes=2.0,
              fator_preco=0.5, validado=False, em_quarentena=True,
              fonte="nao_informada", observacao="sem fonte")]
    res = construir_series(p, v, ev)
    # serie ajustada igual ao original (evento nao aplicado)
    assert res.ajustado_capital.equals(res.original)
    assert len(res.quarentena) == 1
    assert any("Nenhum evento validado" in a for a in res.avisos)


def test_evento_fora_da_cobertura_vira_quarentena_registro():
    datas = ["2020-01-02", "2020-01-03"]
    p, v = _painel(datas, [[10.0], [10.0]], [1000, 1000])
    ev = [Evento(tipo="desdobramento", data_ex="2021-01-01", fator_acoes=2.0,
              fator_preco=0.5, validado=True, fonte="teste")]
    adj, _, regs = ajustar_capital(p, v, ev)
    assert any(r["acao"].startswith("quarentena") for r in regs)
    # precos nao alterados (fora do painel)
    assert adj["A"].tolist() == [10.0, 10.0]


def test_eventos_validos_filtra():
    evs = [
        Evento(tipo="provento", data_ex="2020-01-03", validado=True),
        Evento(tipo="desdobramento", data_ex="2020-01-04", validado=False),
        Evento(tipo="fusao", data_ex="2020-01-05", validado=True, em_quarentena=True),
        Evento(tipo="cisao", validado=True),  # sem data -> descartado
    ]
    v = eventos_validos(evs)
    assert [e.tipo for e in v] == ["provento"]
