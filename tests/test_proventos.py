"""Testes de proventos/ajuste e anti-dupla-contabilizacao (V5)."""

from datetime import date

import pytest

from core.corporate_actions.proventos import (
    Evento,
    aplicar_eventos,
    detectar_dupla_contabilizacao,
    retorno_total,
    serie_ajustada,
)


def _ev(tipo, ex, valor=0.0, fator=1.0, versao=1, retificacao=False, id_evento=None, disp=None):
    return Evento(
        ticker="PETR4",
        tipo=tipo,
        data_ex=ex,
        data_disponibilizacao=disp or ex,
        valor_por_acao=valor,
        fator_ajuste=fator,
        versao=versao,
        retificacao=retificacao,
        id_evento=id_evento,
    )


def test_split_ajusta_precose_proventos_nao_ajustam_precose():
    d0, d1, d2 = date(2025, 1, 1), date(2025, 1, 10), date(2025, 1, 20)
    precos = [(d0, 100.0), (d1, 100.0), (d2, 100.0)]
    # desdobramento 2:1 -> fator 0.5 ANTES do split (ajuste para base pós-split)
    split = _ev("split", d1, fator=0.5, id_evento="spl1")
    adj = serie_ajustada(precos, [split])
    assert adj[0][1] == pytest.approx(50.0)  # preço antes do split ajustado para base pós-split
    assert adj[1][1] == pytest.approx(100.0)  # preço depois do split já na base correta
    assert adj[2][1] == pytest.approx(100.0)
    # Provento (dividend) NAO altera o preco ajustado (e caixa, no retorno total)
    div = _ev("dividend", d2, valor=10.0, id_evento="div1")
    adj2 = serie_ajustada(precos, [split, div])
    assert adj2[2][1] == pytest.approx(100.0)  # dividendo nao muda preco


def test_retorno_total_inclui_provento_uma_vez():
    d0, d1, d2 = date(2025, 1, 1), date(2025, 1, 10), date(2025, 1, 20)
    # precos estaveis 100; dividendo de 10 no ex d2
    precos = [(d0, 100.0), (d1, 100.0), (d2, 100.0)]
    div = _ev("dividend", d2, valor=10.0, id_evento="div1")
    rt = retorno_total(precos, [div])
    # periodo d1->d2: ret = 0 (preco) + 10/100 = 0.10
    assert rt[2][1] == pytest.approx(0.10)
    # periodo d0->d1 sem evento: 0
    assert rt[1][1] == pytest.approx(0.0)


def test_provento_e_split_no_mesmo_ex_sem_dupla_contabilizacao():
    d0, d1 = date(2025, 1, 1), date(2025, 1, 10)
    precos = [(d0, 100.0), (d1, 100.0)]
    split = _ev("split", d1, fator=0.5, id_evento="s1")
    div = _ev("dividend", d1, valor=5.0, id_evento="d1")
    rt = retorno_total(precos, [split, div])
    # Preco ajustado: d0=50 (antes do split), d1=100 (depois do split).
    # r_preco = (100/50 - 1) = 1.0 ; + provento/50 = 0.10 => 1.10
    # (o split nao gera retorn; o provento entra uma vez sobre o preco ajustado anterior)
    assert rt[1][1] == pytest.approx(1.10)
    # E NAO ha alerta de dupla contabilizacao para essa combinacao legitima
    alertas = detectar_dupla_contabilizacao(precos, [split, div])
    assert not any("duplicados" in a for a in alertas)


def test_dedup_por_versao_retificacao_substitui_nao_soma():
    d0, d1 = date(2025, 1, 1), date(2025, 1, 10)
    precos = [(d0, 100.0), (d1, 100.0)]
    # versao 1 provento 10; versao 2 (retificada) provento 12
    v1 = _ev("dividend", d1, valor=10.0, versao=1, id_evento="d1")
    v2 = _ev("dividend", d1, valor=12.0, versao=2, retificacao=True, id_evento="d1")
    rt = retorno_total(precos, [v1, v2])
    # Deve usar apenas a versao 2: 12/100 = 0.12 (nao 22/100)
    assert rt[1][1] == pytest.approx(0.12)


def test_pit_evento_futuro_nao_e_usado():
    d0, d1 = date(2025, 1, 1), date(2025, 1, 10)
    precos = [(d0, 100.0), (d1, 100.0)]
    # Provento divulgado DEPOIS de d1 (nao disponivel no instante d1)
    div = _ev("dividend", d1, valor=10.0, id_evento="d1",
              disp=date(2025, 2, 1))
    # Sem data_referencia, usa (disp <= data_ex? aqui uso o evento)
    rt_sem = retorno_total(precos, [div])
    assert rt_sem[1][1] == pytest.approx(0.10)  # sem referencia, usa o evento
    # Com referencia ANTES da divulgacao, o evento e ignorado
    rt_pit = retorno_total(precos, [div], data_referencia=date(2025, 1, 15))
    assert rt_pit[1][1] == pytest.approx(0.0)  # nao inclui provento nao divulgado


def test_duplicidade_proventos_mesmo_data_alerta():
    d0, d1 = date(2025, 1, 1), date(2025, 1, 10)
    precos = [(d0, 100.0), (d1, 100.0)]
    d1a = _ev("dividend", d1, valor=5.0, id_evento="d1a")
    d1b = _ev("dividend", d1, valor=5.0, id_evento="d1b")  # provavel duplicata
    alertas = detectar_dupla_contabilizacao(precos, [d1a, d1b])
    assert any("proventos_duplicados" in a for a in alertas)


def test_split_fator_invalido_alerta():
    d0, d1 = date(2025, 1, 1), date(2025, 1, 10)
    precos = [(d0, 100.0), (d1, 100.0)]
    split = _ev("split", d1, fator=0.0, id_evento="s0")
    alertas = detectar_dupla_contabilizacao(precos, [split])
    assert any("fator_invalido" in a for a in alertas)


def test_aplicar_eventos_retorna_fator():
    d0 = date(2025, 1, 10)
    split = _ev("grupamento", d0, fator=4.0, id_evento="g1")  # 1 -> 4 acoes
    preco, fator = aplicar_eventos(100.0, [split], data_referencia=d0)
    assert fator == pytest.approx(4.0)
    assert preco == pytest.approx(400.0)
