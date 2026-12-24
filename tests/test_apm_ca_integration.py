"""Testes de integracao CA-APM (V7.4): splits nao disparam stop/tp falsos;
quantidade/niveis escalam por F; PIT (evento futuro nao altera passado)."""
from datetime import date
import pytest

from core.research.position_management.ca_integration import (PosicaoCA,
    ajustar_niveis_evento, evento_afeta_decisao_passada)


def test_desdobramento_2x_escala_niveis_e_quantidade():
    # compra 100 a R$100; stop 90 (10%), alvo 110
    p = PosicaoCA(quantidade=100, preco_entrada_bruto=100.0, stop_bruto=90.0, alvo_bruto=110.0)
    p.aplicar_evento_capital(2.0)  # 2:1
    assert p.quantidade == 200
    assert p.fator_acum == 2.0
    assert p.stop_bruto == pytest.approx(45.0)   # 90/2 (preço caiu pela metade)
    assert p.alvo_bruto == pytest.approx(55.0)
    # distancia relativa preservada: stop e 10% abaixo do preco de entrada (50)
    assert p.stop_bruto == pytest.approx(0.9 * 50.0)
    assert p.alvo_bruto == pytest.approx(1.10 * 50.0)


def test_desdobramento_3x_sapr4():
    p = PosicaoCA(quantidade=1000, preco_entrada_bruto=14.30, stop_bruto=12.87, alvo_bruto=15.73)
    p.aplicar_evento_capital(3.0)
    assert p.quantidade == 3000
    assert p.stop_bruto == pytest.approx(12.87 / 3)
    assert p.alvo_bruto == pytest.approx(15.73 / 3)


def test_trailing_reference_scales():
    p = PosicaoCA(quantidade=100, preco_entrada_bruto=100.0, stop_bruto=90.0)
    p.atualizar_pico(130.0)  # pico 130
    assert p.trailing_ref_bruto == 130.0
    p.aplicar_evento_capital(2.0)
    assert p.trailing_ref_bruto == pytest.approx(65.0)
    assert p.stop_atual(distancia_pct=0.10) == pytest.approx(65.0 * 0.9)


def test_stop_nao_disparado_por_split():
    # preco cai por split de 2x: de 100 -> 50; stop 45 (ajustado). Nao e stop.
    p = PosicaoCA(quantidade=100, preco_entrada_bruto=100.0, stop_bruto=90.0)
    p.aplicar_evento_capital(2.0)  # stop -> 45, preco base 50
    preco_apos_split = 50.0
    stop = p.stop_atual()
    # preco apos split (50) ABAIXO do stop original (90)? Na verdade 50 < 90, mas o
    # stop foi ajustado para 45, entao 50 > 45 -> nao e stop.
    assert preco_apos_split > stop
    # sem ajuste, 50 < 90 daria falso stop:
    assert 50.0 < 90.0  # demonstrando o problema que a integracao evita


def test_grupamento_10_para_1_escala_inversa():
    p = PosicaoCA(quantidade=1000, preco_entrada_bruto=5.0, stop_bruto=4.5, alvo_bruto=5.5)
    p.aplicar_evento_capital(0.1)  # grupamento 10->1 (F=0.1): qtd/10, preco*10
    assert p.quantidade == 100
    assert p.stop_bruto == pytest.approx(45.0)   # 4.5/0.1
    assert p.alvo_bruto == pytest.approx(55.0)


def test_ajustar_niveis_evento():
    stop, alvo = ajustar_niveis_evento(90.0, 110.0, 2.0)
    assert stop == pytest.approx(45.0) and alvo == pytest.approx(55.0)
    stop2, alvo2 = ajustar_niveis_evento(90.0, 110.0, 0.1)
    assert stop2 == pytest.approx(900.0) and alvo2 == pytest.approx(1100.0)


def test_pit_evento_futuro_nao_afeta_passado():
    # decisao em 2020-01-01; evento em 2021-01-01 (futuro) nao afeta
    assert evento_afeta_decisao_passada(date(2021,1,1), date(2020,1,1)) is False
    assert evento_afeta_decisao_passada(date(2019,1,1), date(2020,1,1)) is True
    assert evento_afeta_decisao_passada(date(2020,1,1), date(2020,1,1)) is True


def test_evento_mesmo_dia_afeta():
    assert evento_afeta_decisao_passada(date(2020,1,1), date(2020,1,1)) is True
