"""Testes P16 — Aprendizado Contínuo / Strategy Monitor.

Cobre: monitoramento de estratégias, detecção de deterioração,
rollback e histórico de versões, reavaliação e promoção/rejeição.
Toda série é explicitamente sintética e rotulada como tal.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

import pytest

from core.execution.models import OrdemExecucao, ResultadoExecucao, TradeLedger
from core.knowledge_engine.engine import KnowledgeEngine
from core.strategy_monitor.decisions import DecisoesMonitor
from core.strategy_monitor.detection import detectar_deterioracao, ha_deterioracao_significativa
from core.strategy_monitor.health import avaliar_saude
from core.strategy_monitor.metrics import (
    compute_window_metrics,
    expectancy,
    hit_rate,
    max_drawdown,
    profit_factor,
    sharpe_ratio,
)
from core.strategy_monitor.models import (
    HealthStatus,
    MonitorAction,
    MonitoringObservation,
    Severidade,
    StrategyHealthSnapshot,
)
from core.strategy_monitor.runner import StrategyMonitorRunner

# ---------------------------------------------------------------------------
# Métricas
# ---------------------------------------------------------------------------


def test_sharpe_ratio_retornos_positivos() -> None:
    retornos = [0.001 + 0.0001 * i for i in range(60)]  # variados, positivos
    assert sharpe_ratio(retornos) > 0


def test_sharpe_ratio_retornos_negativos() -> None:
    retornos = [-0.001 - 0.0001 * i for i in range(60)]  # variados, negativos
    assert sharpe_ratio(retornos) < 0


def test_sharpe_ratio_sem_variacao_zero() -> None:
    assert sharpe_ratio([0.005] * 60) == 0.0


def test_max_drawdown_equity_crescente() -> None:
    assert max_drawdown([100.0, 101.0, 102.0, 103.0]) == 0.0


def test_max_drawdown_com_queda() -> None:
    curva = [100.0, 120.0, 80.0, 110.0]
    assert abs(max_drawdown(curva) - (40.0 / 120.0)) < 1e-6


def test_profit_factor() -> None:
    assert profit_factor(100.0, 50.0) == 2.0
    assert profit_factor(0.0, 50.0) == 0.0
    assert profit_factor(100.0, 0.0) == float("inf")


def test_hit_rate() -> None:
    assert hit_rate(7, 10) == 0.7
    assert hit_rate(0, 10) == 0.0
    assert hit_rate(0, 0) == 0.0


def test_expectancy() -> None:
    assert abs(expectancy([1.0, -1.0, 2.0]) - (2.0 / 3.0)) < 1e-6
    assert expectancy([]) == 0.0


def test_compute_window_metrics() -> None:
    m = compute_window_metrics(
        retorno=0.05,
        equity_curve=[100.0, 105.0],
        num_operacoes=4,
        custos=10.0,
        trades_ganhadores=3,
        retorno_medio_trade=0.0125,
        exposicao=0.5,
        turnover=1.0,
        pnl_realizado=50.0,
        pnl_nao_realizado=10.0,
    )
    assert m["retorno"] == 0.05
    assert m["mdd"] == 0.0
    assert m["hit_rate"] == 0.75
    assert m["num_operacoes"] == 4.0


# ---------------------------------------------------------------------------
# Detecção de deterioração
# ---------------------------------------------------------------------------


def _obs(
    strategy_id: str = "STRAT",
    version_id: str = "1",
    sharpe: float = 1.0,
    mdd: float = 0.05,
    retorno: float = 0.1,
    num_operacoes: int = 50,
    sample_size: int = 60,
    profit_factor: float = 1.5,
    turnover: float = 0.5,
    data_quality_flags: Optional[list[str]] = None,
) -> MonitoringObservation:
    return MonitoringObservation(
        observation_id="obs_test",
        strategy_id=strategy_id,
        version_id=version_id,
        as_of=datetime.now(timezone.utc),
        periodo_inicio=date(2025, 1, 1),
        periodo_fim=date(2025, 3, 31),
        retorno=retorno,
        equity_curve=[100.0, 110.0],
        num_operacoes=num_operacoes,
        exposicao=0.5,
        turnover=turnover,
        custos=5.0,
        mdd=mdd,
        sharpe=sharpe,
        sortino=1.0,
        calmar=2.0,
        profit_factor=profit_factor,
        pnl_realizado=50.0,
        pnl_nao_realizado=10.0,
        baseline_retorno=0.08,
        sample_size=sample_size,
        data_quality_flags=data_quality_flags or [],
    )


def test_detecao_sharpe_baixo() -> None:
    obs = _obs(sharpe=0.2, num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs)
    assert any(s.tipo == "sharpe_baixo" for s in sinais)


def test_detecao_drawdown_excedido() -> None:
    obs = _obs(mdd=0.30, num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs)
    assert any(s.tipo == "drawdown_excedido" for s in sinais)


def test_detecao_amostra_insuficiente() -> None:
    obs = _obs(sharpe=1.0, mdd=0.05, num_operacoes=5, sample_size=5)
    sinais = detectar_deterioracao(obs)
    assert any(s.tipo == "amostra_insuficiente" for s in sinais)


def test_detecao_pit_violation() -> None:
    obs = _obs(data_quality_flags=["pit_violation"], num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs)
    pit = [s for s in sinais if s.tipo == "data_quality_pit_violation"]
    assert len(pit) == 1
    assert pit[0].severidade == Severidade.CRITICA


def test_detecao_stale_data() -> None:
    obs = _obs(data_quality_flags=["stale"], num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs)
    assert any(s.tipo == "data_quality_stale" for s in sinais)


def test_detecao_sem_sinais_quando_saudavel() -> None:
    obs = _obs(sharpe=1.0, mdd=0.05, num_operacoes=100, sample_size=100)
    assert detectar_deterioracao(obs) == []


def test_ha_deterioracao_significativa() -> None:
    obs = _obs(mdd=0.45, num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs)
    assert ha_deterioracao_significativa(sinais)


def test_detecao_queda_sharpe_vs_baseline() -> None:
    obs = _obs(sharpe=0.4, num_operacoes=100, sample_size=100)
    base = _obs(sharpe=1.0, num_operacoes=100, sample_size=100)
    sinais = detectar_deterioracao(obs, baseline=base)
    assert any(s.tipo == "sharpe_queda_vs_baseline" for s in sinais)


# ---------------------------------------------------------------------------
# Avaliação de saúde
# ---------------------------------------------------------------------------


def test_avaliar_saude_normal() -> None:
    obs = _obs(sharpe=1.0, mdd=0.05, num_operacoes=100, sample_size=100)
    snap = avaliar_saude(obs)
    assert snap.status == HealthStatus.NORMAL
    assert snap.acao_recomendada == MonitorAction.NAO_AGIR


def test_avaliar_saude_atencao() -> None:
    obs = _obs(sharpe=0.3, mdd=0.05, num_operacoes=100, sample_size=100)
    snap = avaliar_saude(obs)
    assert snap.status == HealthStatus.ATENCAO
    assert snap.acao_recomendada == MonitorAction.NOTIFICAR


def test_avaliar_saude_deteriorada() -> None:
    obs = _obs(mdd=0.45, num_operacoes=100, sample_size=100)
    snap = avaliar_saude(obs)
    assert snap.status == HealthStatus.DETERIORADA
    assert snap.acao_recomendada in (MonitorAction.ROLLBACK, MonitorAction.REAVALIAR)


def test_avaliar_saude_incompleto_pit() -> None:
    obs = _obs(data_quality_flags=["pit_violation"], num_operacoes=100, sample_size=100)
    snap = avaliar_saude(obs)
    assert snap.status == HealthStatus.INCOMPLETO
    assert snap.acao_recomendada == MonitorAction.NAO_AGIR


def test_avaliar_saude_incompleto_amostra() -> None:
    obs = _obs(sharpe=1.0, mdd=0.05, num_operacoes=5, sample_size=5)
    snap = avaliar_saude(obs)
    assert snap.status == HealthStatus.INCOMPLETO
    assert snap.acao_recomendada == MonitorAction.NAO_AGIR


# ---------------------------------------------------------------------------
# Decisões (promoção e rollback)
# ---------------------------------------------------------------------------


def _mk_snap(status: HealthStatus, acao: MonitorAction) -> StrategyHealthSnapshot:
    return StrategyHealthSnapshot(
        snapshot_id="snap_test",
        strategy_id="STRAT",
        version_id="1",
        as_of=datetime.now(timezone.utc),
        status=status,
        score=0.9 if status == HealthStatus.NORMAL else 0.2,
        acao_recomendada=acao,
        sinais=[],
        observacoes_recentes=[],
        evidencias={},
        observacoes_texto="ok",
    )


def test_decisao_promocao_aprovada() -> None:
    dm = DecisoesMonitor()
    snap = _mk_snap(HealthStatus.NORMAL, MonitorAction.PROPOR_CAMPEAO)
    dec = dm.decidir_promocao("STRAT", 1, snap, aprovador="analista")
    assert dec.resultado == "APROVADA"
    assert dec.aprovador == "analista"
    assert dec.strategy_id == "STRAT"
    assert dec.version_id == 1


def test_decisao_promocao_rejeitada_deteriorada() -> None:
    dm = DecisoesMonitor()
    snap = _mk_snap(HealthStatus.DETERIORADA, MonitorAction.ROLLBACK)
    dec = dm.decidir_promocao("STRAT", 1, snap)
    assert dec.resultado == "REJEITADA"


def test_decisao_rollback() -> None:
    dm = DecisoesMonitor()
    rb = dm.decidir_rollback("STRAT", 2, 1, "deterioracao_detectada", aprovador="analista")
    assert rb.strategy_id == "STRAT"
    assert rb.versao_de == 2
    assert rb.versao_para == 1
    assert rb.motivo == "deterioracao_detectada"
    assert rb.aprovador == "analista"


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------


def _resultado_execucao() -> ResultadoExecucao:
    ledger = [
        TradeLedger(
            trade_id="t1",
            strategy_id="STRAT",
            version_id="1",
            ticker="ITUB4",
            lado_entrada="compra",
            preco_entrada=10.0,
            preco_saida=12.0,
            quantidade=100.0,
            custo_entrada=0.3,
            custo_saida=0.36,
            pnl_realizado=164.0,
            timestamp_entrada=date(2025, 1, 2),
            timestamp_saida=date(2025, 1, 10),
            motivo_saida="alvo",
        ),
        TradeLedger(
            trade_id="t2",
            strategy_id="STRAT",
            version_id="1",
            ticker="ITUB4",
            lado_entrada="compra",
            preco_entrada=12.0,
            preco_saida=11.0,
            quantidade=100.0,
            custo_entrada=0.36,
            custo_saida=0.33,
            pnl_realizado=-133.0,
            timestamp_entrada=date(2025, 1, 11),
            timestamp_saida=date(2025, 1, 20),
            motivo_saida="stop",
        ),
    ]
    return ResultadoExecucao(
        capital_inicial=100_000.0,
        caixa_final=101_030.0,
        posicoes={},
        ordens=[
            OrdemExecucao("ITUB4", "compra", 100.0, 10.0, 10.01, 0.3, date(2025, 1, 2), strategy_id="STRAT", version_id="1"),
            OrdemExecucao("ITUB4", "venda", 100.0, 12.0, 11.99, 0.36, date(2025, 1, 10), strategy_id="STRAT", version_id="1"),
        ],
        custos_total=0.66,
        patrimonio_final=101_030.0,
        patrimonio_serie=[100_000.0 + i * 10.0 for i in range(40)],
        trade_ledger=ledger,
        strategy_id="STRAT",
        version_id="1",
    )


def test_runner_construir_observacao() -> None:
    ke = KnowledgeEngine()
    runner = StrategyMonitorRunner(ke)
    res = _resultado_execucao()
    obs = runner.construir_observacao(
        strategy_id="STRAT",
        version_id="1",
        as_of=datetime(2025, 1, 31, tzinfo=timezone.utc),
        resultado=res,
        periodo_inicio=date(2025, 1, 1),
        periodo_fim=date(2025, 1, 31),
    )
    assert obs.strategy_id == "STRAT"
    assert obs.version_id == "1"
    assert obs.num_operacoes == 2
    assert obs.pnl_realizado == pytest.approx(31.0)
    assert obs.custos == 0.66
    assert len(obs.equity_curve) == 40


def test_runner_avaliar_normal() -> None:
    ke = KnowledgeEngine()
    runner = StrategyMonitorRunner(ke)
    res = _resultado_execucao()
    snap, obs, (acao, promocao, rollback) = runner.avaliar(
        strategy_id="STRAT",
        version_id="1",
        as_of=datetime(2025, 1, 31, tzinfo=timezone.utc),
        resultado=res,
        periodo_inicio=date(2025, 1, 1),
        periodo_fim=date(2025, 1, 31),
    )
    assert snap.status in (HealthStatus.NORMAL, HealthStatus.ATENCAO)
    assert acao in (MonitorAction.NAO_AGIR, MonitorAction.NOTIFICAR)
    assert promocao is None or promocao.resultado in ("APROVADA", "REJEITADA")
    assert rollback is None


def test_runner_listar_observacoes() -> None:
    ke = KnowledgeEngine()
    runner = StrategyMonitorRunner(ke)
    res = _resultado_execucao()
    runner.avaliar(
        strategy_id="STRAT_A",
        version_id="1",
        as_of=datetime(2025, 1, 31, tzinfo=timezone.utc),
        resultado=res,
        periodo_inicio=date(2025, 1, 1),
        periodo_fim=date(2025, 1, 31),
    )
    runner.avaliar(
        strategy_id="STRAT_B",
        version_id="1",
        as_of=datetime(2025, 1, 31, tzinfo=timezone.utc),
        resultado=res,
        periodo_inicio=date(2025, 1, 1),
        periodo_fim=date(2025, 1, 31),
    )
    assert len(runner.listar_observacoes("STRAT_A")) == 1
    assert len(runner.listar_observacoes()) == 2


# ---------------------------------------------------------------------------
# Knowledge Engine: promoção e estado DESATIVADA
# ---------------------------------------------------------------------------


def test_ke_promocao_atualiza_versao_atual_e_ativa() -> None:
    ke = KnowledgeEngine()
    r = ke.registrar_estrategia("SMA Cross", "desc", "sma", ativo="ITUB4", setor="Bancos")
    assert r.sucesso
    sid = r.strategy_id
    vr = ke.registrar_versao(sid, {"fast": 10}, {}, {"sharpe": 1.0}, date(2026, 1, 1), "backtest")
    assert vr.sucesso
    versao_obj = ke.buscar_versao(sid, vr.versao)
    assert versao_obj is not None
    dec = ke.promover_estrategia(sid, versao_obj.id, observacoes="promo teste", aprovador="ana")
    assert dec.sucesso
    estrat = ke.buscar_estrategia(sid)
    assert estrat is not None
    assert estrat.strategy.ativa is True
    assert estrat.strategy.versao_atual == vr.versao
    rec = ke.versao_recomendada(sid)
    assert rec is not None
    assert rec.versao == vr.versao


def test_ke_versao_recomendada_none_sem_promocao() -> None:
    ke = KnowledgeEngine()
    r = ke.registrar_estrategia("X", "d", "t")
    ke.registrar_versao(r.strategy_id, {}, {}, {}, date(2026, 1, 1), "bt")
    assert ke.versao_recomendada(r.strategy_id) is None


def test_ke_definir_homologacao_desativada() -> None:
    ke = KnowledgeEngine()
    r = ke.registrar_estrategia("Y", "d", "t")
    res = ke.definir_homologacao(r.strategy_id, "DESATIVADA")
    assert res.sucesso
    estrat = ke.buscar_estrategia(r.strategy_id)
    assert estrat is not None
    assert estrat.strategy.estado_homologacao == "DESATIVADA"


# ---------------------------------------------------------------------------
# TradeLedger e ResultadoExecucao
# ---------------------------------------------------------------------------


def test_resultado_execucao_tem_trade_ledger() -> None:
    res = _resultado_execucao()
    assert len(res.trade_ledger) == 2
    assert res.trade_ledger[0].pnl_realizado == 164.0
    assert res.trade_ledger[1].pnl_realizado == -133.0
    assert res.strategy_id == "STRAT"
    assert res.version_id == "1"


# ---------------------------------------------------------------------------
# Severidade enum
# ---------------------------------------------------------------------------


def test_severidade_valores() -> None:
    assert Severidade.CRITICA.value == "critica"
    assert Severidade.ALTA.value == "alta"
    assert Severidade.MEDIA.value == "media"
    assert Severidade.BAIXA.value == "baixa"
