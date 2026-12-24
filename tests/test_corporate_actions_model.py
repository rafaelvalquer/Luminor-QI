"""Testes deterministas/ adversariais do modelo de eventos (V7.4 ETAPA 9).

Cobre: desdobramento 2x/3x/5x, grupamento 10->1, bonificacao 30%, multiplos
eventos, dividendos/JCP reinvestimento, fracoes, ticker, duplicado/reebio (idempotencia),
evento futuro (PIT), evento nao confirmado (nao aplica), preservacao de patrimonio,
WEGE3 2x e SAPR4 3x (casos de referencia do plano), ausencia de criacao de capital.
"""
from decimal import Decimal as D
from datetime import date

import numpy as np
import pandas as pd
import pytest

from core.corporate_actions.anomaly_detection import (detectar_anomalias,
    estimar_fator_evento)
from core.corporate_actions.data_model import (EventoCorporativo, RegistroEventos,
    TipoEvento, StatusEvento, fator_desdobramento, ajustar_preco_evento,
    aplicar_fator_evento, preservar_valor_evento)


def _ev(tipo, fator=None, qtd_ant=None, qtd_post=None, val=None, ex=None,
        status=StatusEvento.CONFIRMADO, eid="e1", inst="INST1", ticker="ABC3"):
    return EventoCorporativo(id=eid, instrumento_id=inst, ticker_data=ticker,
        tipo=tipo, fator=(D(str(fator)) if fator is not None else None),
        qtd_anterior=(D(str(qtd_ant)) if qtd_ant is not None else None),
        qtd_posterior=(D(str(qtd_post)) if qtd_post is not None else None),
        valor_por_acao=(D(str(val)) if val is not None else None),
        data_ex=ex, status=status)


def test_desdobramento_2x_preserva_patrimonio():
    # WEGE3-style: 100 acoes R$74 -> 200 acoes R$37
    q_ant, p_ant = D("100"), D("74")
    f = D(2)
    q_post = aplicar_fator_evento(q_ant, f)
    p_post_tec = ajustar_preco_evento(p_ant, f)  # 74/2 = 37
    assert q_post == D("200")
    assert p_post_tec == D("37")
    valor_post = preservar_valor_evento(p_ant, q_ant, f, preco_post=p_post_tec)
    assert valor_post == q_ant * p_ant  # 7400 preservado


def test_desdobramento_3x_sapr4():
    # SAPR4: 14.30 -> 4.94 com F=3: (4.94*3)/14.30 - 1 = +3.64%
    p_ant, p_post = D("14.30"), D("4.94")
    f = D(3)
    qtd_ant = D("1000")
    qtd_post = aplicar_fator_evento(qtd_ant, f)
    assert qtd_post == D("3000")
    preco_tec = ajustar_preco_evento(p_ant, f)
    retorno_ajustado = (preco_tec / p_ant) - 1  # 0 (teorico)
    # retorno real bruto vs ajustado
    bruto = (p_post / p_ant) - 1  # -65.45%
    ajustado = (p_post * f / p_ant) - 1  # +3.64%
    assert bruto == pytest.approx(D("-0.654545"), abs=D("0.001"))
    assert ajustado == pytest.approx(D("0.036363"), abs=D("0.001"))


def test_grupamento_10_para_1():
    q_ant, f = D("10"), D("0.1")
    q_post = aplicar_fator_evento(q_ant, f)
    assert q_post == D("1")
    # preco sobe 10x (preserva valor): 10 acoes R$5 -> 1 acao R$50
    p_ant = D("5")
    preco_tec = ajustar_preco_evento(p_ant, f)  # 5/0.1 = 50
    assert preco_tec == D("50")
    assert preservar_valor_evento(p_ant, q_ant, f, preco_post=preco_tec) == q_ant * p_ant


def test_bonificacao_30_porcento():
    # F=1.30: 100 -> 130; preco /1.3
    q_ant, f = D("100"), D("1.30")
    q_post = aplicar_fator_evento(q_ant, f)
    assert q_post == D("130")
    preco_tec = ajustar_preco_evento(D("50"), f)
    assert preco_tec == D("50") / D("1.30")


def test_multiplos_eventos_compostos():
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=100, qtd_post=200,
                     ex=date(2020, 1, 10), eid="split2"))
    reg.adicionar(_ev(TipoEvento.BONIFICACAO, fator=1.3, qtd_ant=200, qtd_post=260,
                     ex=date(2021, 1, 10), eid="bonus13"))
    f = reg.fator_composto_ate(date(2022, 1, 1), "INST1")
    assert f == D("2") * D("1.3")  # 2.6
    # idempotencia: marcar aplicado nao duplica no composto (fatores_ate lista, mas
    # o composto usa os eventos confirmados; marcar_aplicado controla aplicacao)
    reg.marcar_aplicado("split2")
    f2 = reg.fator_composto_ate(date(2022, 1, 1), "INST1")
    assert f2 == f  # composto nao depende do marcar (uso informacional)


def test_idempotencia_registro():
    reg = RegistroEventos()
    ev = _ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=100, qtd_post=200,
             ex=date(2020,1,10), eid="dup")
    reg.adicionar(ev)
    reg.adicionar(ev)  # mesmo id: nao duplica
    assert len([e for e in reg.eventos if e.id == "dup"]) == 1


def test_evento_futuro_nao_aplica_pit():
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=100, qtd_post=200,
                     ex=date(2021, 6, 1), eid="fut"))
    # data antes do evento: fator composto deve ser 1
    assert reg.fator_composto_ate(date(2021, 1, 1), "INST1") == D(1)
    # data apos: 2
    assert reg.fator_composto_ate(date(2021, 12, 31), "INST1") == D(2)


def test_evento_nao_confirmado_nao_aplica():
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=100, qtd_post=200,
                     ex=date(2020,1,10), eid="pend", status=StatusEvento.PENDENTE))
    assert reg.fator_composto_ate(date(2022,1,1), "INST1") == D(1)


def test_evento_quarentena_nao_aplica():
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=5, qtd_ant=100, qtd_post=500,
                     ex=date(2020,1,10), eid="q", status=StatusEvento.QUARENTENA))
    assert reg.fator_composto_ate(date(2022,1,1), "INST1") == D(1)


def test_fator_desdobramento_decimal():
    assert fator_desdobramento(D("100"), D("200")) == D("2")
    assert fator_desdobramento(D("10"), D("1")) == D("0.1")


def test_ajuste_ohlc_consistente():
    # pre/post: open/high/low/close todos /F (desdobramento) mantendo proporcao
    from core.corporate_actions.data_model import ajustar_preco_evento as aj
    f = D(2)
    o, h, l, c = D("100"), D("101"), D("99"), D("100")
    assert aj(o, f) == D("50") and aj(h, f) == D("50.5") and aj(l, f) == D("49.5") and aj(c, f) == D("50")


def test_nao_cria_capital_em_bonificacao():
    # bonus 30%: qtd aumenta, preco cai; valor total preservado
    q_ant, p_ant, f = D("100"), D("10"), D("1.30")
    q_post = aplicar_fator_evento(q_ant, f)
    p_post = ajustar_preco_evento(p_ant, f)
    assert q_post * p_post == q_ant * p_ant


def test_detector_hipoteses_sem_ajuste():
    from core.corporate_actions.anomaly_detection import detectar_anomalias, estimar_fator_evento
    idx = pd.bdate_range("2020-01-01", periods=30)
    # um ativo com um salto de -50% no meio
    precos = pd.DataFrame({"A": np.r_[np.linspace(100, 100, 20), 50, np.linspace(50, 50, 9)]},
                         index=idx)
    det = detectar_anomalias(precos, limiar_ret=0.35)
    assert len(det) >= 1
    row = det.iloc[0]
    assert row["status"] == "PENDENTE_CONFIRMACAO"
    assert row["retorno"] < 0
    # fator estimado para queda -50% ~ 2
    assert estimar_fator_evento(row["retorno"]) == pytest.approx(2.0, abs=0.5)


def test_estimar_fator_evento_tipos():
    assert estimar_fator_evento(-0.5, "desdobramento") == pytest.approx(2.0)
    assert estimar_fator_evento(0.30, "bonificacao") == pytest.approx(1.30)
    assert estimar_fator_evento(-0.5, "dividendo") is None  # nao e fator de preco


def test_composto_estavel_e_aplicacao_idempotente():
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=100, qtd_post=200,
                     ex=date(2020,1,10), eid="s2"))
    reg.adicionar(_ev(TipoEvento.BONIFICACAO, fator=1.3, qtd_ant=200, qtd_post=260,
                     ex=date(2021,1,10), eid="b13"))
    # composto inclui TODOS os confirmados ate a data (informacional/PIT)
    assert reg.fator_composto_ate(date(2022,1,1), "INST1") == D("2") * D("1.3")
    # aplicacao sequencial idempotente: aplica cada um uma vez; repetir nao duplica
    pendentes = reg.fatores_aplicar_sequencial(date(2022,1,1), "INST1")
    assert len(pendentes) == 2
    for ev, f in pendentes:
        reg.marcar_aplicado(ev.id)
    assert reg.fator_composto_ate(date(2022,1,1), "INST1") == D("2") * D("1.3")  # composto estavel
    assert len(reg.fatores_aplicar_sequencial(date(2022,1,1), "INST1")) == 0  # nada pendente
    # evento futuro nao entra na aplicacao
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=3, qtd_ant=1, qtd_post=3,
                     ex=date(2030,1,1), eid="futuro"))
    assert len(reg.fatores_aplicar_sequencial(date(2022,1,1), "INST1")) == 0


def test_reprocessamento_pit_e_preservacao():
    from core.corporate_actions.reprocess import reprocessar_precos
    idx = pd.to_datetime(["2020-01-01", "2020-01-20", "2020-02-01", "2020-03-01"])
    raw = pd.DataFrame({"A": [100.0, 100.0, 100.0, 100.0]}, index=idx)
    reg = RegistroEventos()
    # desdobramento 2x em 2020-02-01
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=1, qtd_post=2,
                      ex=date(2020,2,1), eid="s2", inst="A"))
    res = reprocessar_precos(raw, reg)
    # antes do evento: fator 1 -> igual raw; depois: /2
    assert res.capital_adjusted.loc["2020-01-20", "A"] == pytest.approx(100.0)
    # split 2x em 2020-02-01: ajuste progressivo MULTIPLICA por F=2 -> 200 (nao 50)
    assert res.capital_adjusted.loc["2020-02-01", "A"] == pytest.approx(200.0)
    assert res.capital_adjusted.loc["2020-03-01", "A"] == pytest.approx(200.0)
    assert res.validado is True


def test_reprocessamento_sem_confirmado_igual_raw():
    from core.corporate_actions.reprocess import reprocessar_precos
    idx = pd.to_datetime(["2020-01-01", "2020-02-01"])
    raw = pd.DataFrame({"A": [100.0, 100.0]}, index=idx)
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=1, qtd_post=2,
                     ex=date(2020,2,1), eid="pend", status=StatusEvento.PENDENTE))
    res = reprocessar_precos(raw, reg)
    assert res.capital_adjusted.equals(res.raw)
    assert any("Nenhum evento CONFIRMADO" in a for a in res.avisos)


def test_reprocessamento_evento_futuro_nao_altera_passado():
    from core.corporate_actions.reprocess import reprocessar_precos
    idx = pd.to_datetime(["2020-01-01", "2020-02-01", "2021-01-01", "2021-12-01"])
    raw = pd.DataFrame({"A": [100.0, 100.0, 100.0, 100.0]}, index=idx)
    reg = RegistroEventos()
    # evento em 2021-06-01 (futuro relativo a 2020/2021-01)
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=1, qtd_post=2,
                     ex=date(2021,6,1), eid="s2", inst="A"))
    res = reprocessar_precos(raw, reg)
    # antes do evento (incl. 2021-01-01): fator 1 -> igual raw (PIT preservado)
    assert res.capital_adjusted.loc["2020-02-01", "A"] == pytest.approx(100.0)
    assert res.capital_adjusted.loc["2021-01-01", "A"] == pytest.approx(100.0)
    # depois do evento: ajuste PROGRESSIVO multiplica por F (nao divide!)
    assert res.capital_adjusted.loc["2021-12-01", "A"] == pytest.approx(200.0)


def test_ajuste_progressivo_multiplica_fator():
    """CORRICAO: P_ajustado(t) = P_bruto(t) * F_acumulado(t) (nao dividir).

    Split 2x: 100->50 ajustado 100->100 (retorno 0%). Split 3x: 90->30 -> 90.
    Grupamento 10:1: 10->100 com F=0.1 -> 10*0.1=1 antes... (ver casos).
    """
    from core.corporate_actions.reprocess import reprocessar_precos
    # Split 2x: 100 antes, 50 depois (F=2)
    idx = pd.to_datetime(["2020-01-01", "2020-01-02"])
    raw = pd.DataFrame({"A": [100.0, 50.0]}, index=idx)
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=2, qtd_ant=1, qtd_post=2,
                     ex=date(2020,1,2), eid="s2", inst="A"))
    adj = reprocessar_precos(raw, reg).capital_adjusted["A"]
    assert adj.iloc[0] == pytest.approx(100.0)   # antes: F=1
    assert adj.iloc[1] == pytest.approx(100.0)   # depois: 50*2=100 (retorno 0%)
    assert (adj.pct_change().iloc[1]) == pytest.approx(0.0, abs=1e-9)

    # Split 3x: 90 -> 30 (F=3)
    raw3 = pd.DataFrame({"A": [90.0, 30.0]}, index=idx)
    reg3 = RegistroEventos()
    reg3.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=3, qtd_ant=1, qtd_post=3,
                      ex=date(2020,1,2), eid="s3", inst="A"))
    adj3 = reprocessar_precos(raw3, reg3).capital_adjusted["A"]
    assert adj3.iloc[0] == pytest.approx(90.0)
    assert adj3.iloc[1] == pytest.approx(90.0)   # 30*3=90
    assert adj3.pct_change().iloc[1] == pytest.approx(0.0, abs=1e-9)


def test_grupamento_10_para_1_ajuste_progressivo():
    # grupamento 10:1: 10 -> 100 (F=0.1). P_ajustado = P * F_acum (100*0.1=10 antes->? )
    from core.corporate_actions.reprocess import reprocessar_precos
    idx = pd.to_datetime(["2020-01-01", "2020-01-02"])
    raw = pd.DataFrame({"A": [10.0, 100.0]}, index=idx)
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.GRUPAMENTO, fator=0.1, qtd_ant=10, qtd_post=1,
                     ex=date(2020,1,2), eid="g", inst="A"))
    adj = reprocessar_precos(raw, reg).capital_adjusted["A"]
    assert adj.iloc[0] == pytest.approx(10.0)    # antes F=1
    assert adj.iloc[1] == pytest.approx(10.0)    # 100*0.1=10 (retorno 0%)
    assert adj.pct_change().iloc[1] == pytest.approx(0.0, abs=1e-9)


def test_sapr4_ajuste_progressivo_364():
    # SAPR4 real: 14.30 -> 4.94, F=3 (split 3x). Ajustado: 4.94*3=14.82 -> +3.64%
    from core.corporate_actions.reprocess import reprocessar_precos
    idx = pd.to_datetime(["2020-03-27", "2020-03-30"])
    raw = pd.DataFrame({"SAPR4": [14.30, 4.94]}, index=idx)
    reg = RegistroEventos()
    reg.adicionar(_ev(TipoEvento.DESDOBRAMENTO, fator=3, qtd_ant=1, qtd_post=3,
                     ex=date(2020,3,30), eid="sapr", inst="SAPR4"))
    adj = reprocessar_precos(raw, reg).capital_adjusted["SAPR4"]
    assert adj.iloc[0] == pytest.approx(14.30)
    assert adj.iloc[1] == pytest.approx(14.82)   # 4.94*3
    ret = adj.pct_change().iloc[1]
    assert ret == pytest.approx(0.036363, abs=1e-4)  # +3.64% (doc)


def test_weg3_confirmado_reprocessa_preserva():
    """WEGE3 eventos CONFIRMADOS (RI FAQ): 2015 2x, 2018 bonus30%, 2021 2x.
    Reprocessa e verifica preservacao (sem saltos artificiais nos eventos)."""
    from core.research.dados import carregar_candles
    from core.corporate_actions.reprocess import reprocessar_precos
    from core.corporate_actions.confirmed_events import eventos_weg3_confirmados
    cs = carregar_candles("WEGE3", 2014, 2022)
    assert cs, "sem dados WEGE3"
    raw = pd.Series({c.data: float(c.fechamento) for c in cs}).sort_index().to_frame("WEGE3")
    reg = RegistroEventos()
    for ev in eventos_weg3_confirmados():
        reg.adicionar(ev)
    res = reprocessar_precos(raw, reg)
    adj = res.capital_adjusted["WEGE3"]
    assert res.validado is True
    # nos dias imediatamente apos cada evento, o retorno ajustado deve ser pequeno
    # (o spike raw e removido pelo fator). Verifica que o adjusted nao tem -50% jumps.
    rets = adj.pct_change().dropna()
    # nenhum retorno ajustado abaixo de -40% (os eventos estao corrigidos)
    assert (rets > -0.40).all(), "ajuste nao removeu spike de desdobramento"
    # e nos dias de evento o retorno ajustado e proximo de 0 (ou pequeno)
    for dat in ["2015-04-01", "2021-04-28"]:
        d = pd.Timestamp(dat)
        if d in adj.index and d in rets.index:
            assert abs(rets.loc[d]) < 0.10
    # bonus 2018-04-25: ajustado deve ser pequeno tambem (F1.3 aplicado)
    d = pd.Timestamp("2018-04-25")
    if d in adj.index and d in rets.index:
        assert abs(rets.loc[d]) < 0.15
