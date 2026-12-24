"""Testes de conhecimento matemático do MotorExecucao (V6.2 ETAPA 2 item 6)."""
import pytest
from core.execution import MotorExecucao, ExecucaoConfig


def _run(closes, sinais, corretagem=0.0, emol=0.0, slip=0.0, fator=0.02, stop=0.0, alvo=0.0):
    cfg = ExecucaoConfig(capital_inicial=100000.0, taxa_corretagem=corretagem,
                         taxa_emolumentos=emol, slippage=slip, fator_alocacao=fator,
                         stop_pct=stop, alvo_pct=alvo)
    n = len(closes)
    class S:
        def __init__(self): self.i = 0
        def __call__(self, t, ts, p):
            v = sinais[self.i] if self.i < n else 0
            self.i += 1
            return v
    series = {"A": [(f"2020-01-0{i}", closes[i-1], closes[i-1]+1, closes[i-1]-1, closes[i-1])
                    for i in range(1, n+1)]}
    return MotorExecucao(cfg).executar(series, S(), strategy_id="test")


def test_conhecimento_compra_venda_lucro():
    """100 ações @20 -> 100 @22, custos zero: lucro exatamente 200."""
    r = _run([20,20,20,22,22], [1,0,0,-1,0])
    assert r.reconciliado
    assert r.caixa_final == pytest.approx(100200.0)
    assert len(r.trade_ledger) == 1
    t = r.trade_ledger[0]
    assert t.quantidade == pytest.approx(100.0)
    assert t.preco_entrada == pytest.approx(20.0)
    assert t.preco_saida == pytest.approx(22.0)
    assert t.pnl_realizado == pytest.approx(200.0)
    assert t.custo_entrada == 0.0 and t.custo_saida == 0.0


def test_conhecimento_prejuizo():
    """100 @20 -> 100 @18: prejuízo 200."""
    r = _run([20,20,20,18,18], [1,0,0,-1,0])
    assert r.caixa_final == pytest.approx(99800.0)
    assert r.trade_ledger[0].pnl_realizado == pytest.approx(-200.0)


def test_custos_configurados_exatos():
    """Com 0,3%+0,3% e slippage 0,1% por lado, custos > 0 e PnL < bruto."""
    r = _run([20,20,20,22,22], [1,0,0,-1,0],
             corretagem=0.003, emol=0.003, slip=0.001, fator=0.02)
    assert r.custos_total > 0
    assert r.trade_ledger[0].pnl_realizado < 200.0
    # patrimônio = caixa (sem posição final) e reconcilia
    assert r.patrimonio_final == pytest.approx(r.caixa_final)
    assert r.reconciliado


def test_alavancagem_limitada_a_caixa():
    """fator_alocacao > 1 não gera alavancagem: caixa final não explosivo + alerta."""
    r = _run([20,20,20,22,22], [1,0,0,-1,0], fator=5.0)
    assert any("fator_alocacao_limitado" in a for a in r.alertas)
    assert r.caixa_final == pytest.approx(110000.0)  # 1x alocado, +10%
    assert r.reconciliado


def test_stop_e_alvo_com_motivo():
    """Stop e alvo disparam com motivo correto e preço de execução."""
    rs = _run([20,20,18.5,18.5,18.5], [1,0,0,0,0], stop=0.05)
    assert rs.trade_ledger[0].motivo_saida == "stop"
    assert rs.trade_ledger[0].preco_saida == pytest.approx(18.5)
    assert rs.trade_ledger[0].pnl_realizado == pytest.approx(-150.0)

    ra = _run([20,20,22,22,22], [1,0,0,0,0], alvo=0.10)
    assert ra.trade_ledger[0].motivo_saida == "alvo"
    assert ra.trade_ledger[0].preco_saida == pytest.approx(22.0)
    assert ra.trade_ledger[0].pnl_realizado == pytest.approx(200.0)


def test_duas_rotacoes_completas():
    """Duas voltas: 20->22 (+200) e 22->20 (-200?) etc; ledger com 2 trades."""
    # buy bar0 (exec bar1 20), sell bar2 (exec bar3 22), buy bar3 (exec bar4 20), final liq.
    r = _run([20,20,22,22,20], [1,0,-1,1,0])
    assert len(r.trade_ledger) == 2
    assert r.trade_ledger[0].pnl_realizado == pytest.approx(200.0)
    assert r.trade_ledger[1].motivo_saida == "liquidacao_final"
    assert r.reconciliado


def test_venda_sem_posicao_rejeitada():
    """Venda sem posição é registrada como rejeitada/alerta, não cria patrimônio."""
    r = _run([20,20,20], [0,-1,0])
    assert len(r.rejeitadas) >= 1 or any("venda_sem_posicao" in a for a in r.alertas)
    assert r.caixa_final == pytest.approx(100000.0)


def test_caixa_nunca_negativo_com_custos_maximos():
    """fator=1 com custos altos não deixa caixa negativo (quantidade ajustada)."""
    r = _run([20,20,20,22,22], [1,0,0,-1,0], fator=1.0,
             corretagem=0.10, emol=0.10, slip=0.05)
    assert r.caixa_final > 0
    assert r.reconciliado
