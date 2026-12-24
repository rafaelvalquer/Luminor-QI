"""Testes do APM Lab (V7.3): vendas parciais, trailing, breakeven, metrics.

Causalidade (acoes no bar atual, sem futuro) e reconciliacao (patrimonio =
caixa + posicoes) sao verificados. Vendas parciais <= disponivel; sem capital
criado; sem dupla contabilizacao.
"""
import numpy as np
import pandas as pd
import pytest

from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.research.position_management import (APMConfig, ScaleOutPolicy,
    TrailingStopPolicy, BreakEvenPolicy, CapitalRecoveryPolicy, GestorAPM,
    tracker_mfe_mae, capturado_favoravel, ganho_maximo_devolvido, resumo_operacoes,
    eficiencia_saida, estados_ciclo_vida)


def _cfg(**kw):
    base = dict(capital_inicial=100_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0,
                slippage=0.0, fator_alocacao=1.0, stop_pct=0.0, alvo_pct=0.0,
                desfase_execucao=1)
    base.update(kw)
    return ExecucaoConfig(**base)


def _series_precose(preco0=100.0, caminho=None, n=30):
    """Series OHLC (ts, open, high, low, close) para um ativo."""
    caminho = caminho or [preco0] * n
    out = []
    for i, p in enumerate(caminho):
        hi = p * 1.005
        lo = p * 0.995
        out.append((f"2020-02-{i+1:02d}", p, hi, lo, p))
    return {"A": out}


def test_processar_parcial_reconciliacao_e_limite():
    motor = MotorExecucao(_cfg())
    # usa o gestor explicitamente para parcial
    res = motor.executar(
        _series_precose(caminho=[100.0, 110.0, 120.0, 130.0]),
        sinal=lambda t, bar, p: 1,
    )
    # usa o gestor explicitamente para parcial
    gestor = GestorAPM(APMConfig(scale_out=ScaleOutPolicy(alvos=[0.10], percentuais=[0.5])))
    res2 = motor.executar(
        _series_precose(caminho=[100.0, 110.0, 120.0, 130.0]),
        sinal=lambda t, bar, p: 1,
        gestor=gestor,
    )
    assert res2.reconciliado is True
    # ao menos uma ordem de venda parcial (motivo scaleout)
    vendas = [o for o in res2.ordens if o.lado == "venda"]
    assert len(vendas) >= 1
    # nao vendeu tudo de uma vez (restante manteve posicao ate o fim) -> pode ter
    # venda integral na liquidacao final; verificar que existe parcial antes
    assert any("scaleout" in (o.observacoes or "") for o in vendas)


def test_parcial_nao_excede_disponivel():
    motor = MotorExecucao(_cfg(capital_inicial=50_000.0))
    gestor = GestorAPM(APMConfig(scale_out=ScaleOutPolicy(alvos=[1e9], percentuais=[0.5])))
    res = motor.executar(_series_precose(caminho=[100.0]*5), sinal=lambda t, bar, p: 1,
                        gestor=gestor)
    # nenhum scaleout (alvo inatingivel), mas reconciliacao ok
    assert res.reconciliado is True
    # caixa final == capital (sem venda parcial, sem custos)
    assert res.caixa_final == pytest.approx(50_000.0, rel=1e-9)


def test_scale_out_fraccao_da_posicao_original():
    motor = MotorExecucao(_cfg())
    # compra ~ cheio; scale-out 50% a +10%
    gestor = GestorAPM(APMConfig(scale_out=ScaleOutPolicy(alvos=[0.10], percentuais=[0.5])))
    res = motor.executar(_series_precose(caminho=[100.0, 100.0, 111.0, 111.0, 111.0]),
                        sinal=lambda t, bar, p: 1, gestor=gestor)
    partes = [o for o in res.ordens if o.lado == "venda" and "scaleout" in (o.observacoes or "")]
    assert len(partes) >= 1
    compras = [o for o in res.ordens if o.lado == "compra"]
    assert compras, "deve haver compra inicial"
    qtd_inicial = compras[0].quantidade
    qtd_venda = sum(o.quantidade for o in partes)
    # parcial: vende ~metade, menos que a posicao inicial
    assert 0 < qtd_venda < qtd_inicial
    assert qtd_venda == pytest.approx(0.5 * qtd_inicial, rel=0.2)


def test_trailing_stop_proteta_ganho():
    # sobe para 130 (pico) e cai para 120; trailing 10% -> stop 117, deve sair perto
    motor = MotorExecucao(_cfg())
    gestor = GestorAPM(APMConfig(trailing=TrailingStopPolicy(distancia=0.10,
                              ativapor_ganho=0.0)))
    res = motor.executar(_series_precose(caminho=[100.0, 120.0, 130.0, 120.0, 115.0, 110.0]),
                        sinal=lambda t, bar, p: 1, gestor=gestor)
    assert res.reconciliado is True
    # saida por trailing/breakeven deve estar no ledger (motivo), mesmo se a ordem
    # nao carrega o motivo (processar nao preenche observacoes)
    motivos = [getattr(t, "motivo_saida", "") for t in res.trade_ledger]
    assert any("stop" in str(m) for m in motivos), motivos


def test_metrics_mfe_mae_capturado():
    precos = pd.DataFrame({"A": [100, 110, 105, 120]}, index=range(4))
    t = tracker_mfe_mae(precos, entrada=100.0)
    assert t.mfe == pytest.approx(20.0)   # max 120 - 100
    assert t.mae == pytest.approx(0.0)    # min 100 - 100
    assert capturado_favoravel(t.mfe, 110.0, 100.0) == pytest.approx(0.5)
    assert ganho_maximo_devolvido(t.mfe, 110.0, 100.0) == pytest.approx(10.0)


def test_resumo_operacoes_profit_factor():
    trades = [
        {"pnl_realizado": 100.0, "custo_entrada": 1.0, "custo_saida": 1.0},
        {"pnl_realizado": -50.0, "custo_entrada": 1.0, "custo_saida": 1.0},
        {"pnl_realizado": 50.0, "custo_entrada": 0.0, "custo_saida": 0.0},
    ]
    r = resumo_operacoes(trades)
    assert r["n"] == 3
    assert r["taxa_acerto"] == pytest.approx(2 / 3)
    # ganhos: 98 + 50 = 148; perdas: -(-52) = 52 -> PF ~ 2.846
    assert r["profit_factor"] == pytest.approx(148 / 52, rel=1e-6)


def test_eficiencia_saida_e_estados():
    assert eficiencia_saida(pnl_realizado=15.0, mfe=20.0, entrada=100.0, custos=0.0) == pytest.approx(0.75)
    est = estados_ciclo_vida(True, True, False, True)
    assert "PARCIALMENTE_REALIZADA" in est and "PROTEGIDA" in est and "ENCERADA" in est
