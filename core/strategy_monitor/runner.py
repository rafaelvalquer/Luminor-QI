"""Runner de monitoramento de estratégias (P16).

Consome execuções (paper/live) e candles, constrói observações
point-in-time, executa health check e expõe decisões. Pode ser chamado
por um scheduler externo (APScheduler) ou manualmente.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Optional

from core.execution.models import ResultadoExecucao
from core.knowledge_engine.engine import KnowledgeEngine
from core.strategy_monitor.decisions import DecisoesMonitor
from core.strategy_monitor.health import avaliar_saude
from core.strategy_monitor.metrics import compute_window_metrics
from core.strategy_monitor.models import (
    MonitorAction,
    MonitoringObservation,
    StrategyHealthSnapshot,
    StrategyMonitorConfig,
)


class StrategyMonitorRunner:
    """Loop de monitoramento point-in-time.

    Cada chamada de `avaliar` processa uma janela de dados para uma
    estratégia/versão e devolve o snapshot + decisões recomendadas.
    """

    def __init__(
        self,
        knowledge_engine: KnowledgeEngine,
        config: Optional[StrategyMonitorConfig] = None,
    ) -> None:
        """Inicializa o runner com engine de conhecimento e configuração."""
        self.ke = knowledge_engine
        self.config = config or StrategyMonitorConfig()
        self.decisoes = DecisoesMonitor(config=self.config)
        self._observacoes: list[MonitoringObservation] = []
        self._snapshots: list[StrategyHealthSnapshot] = []

    def _nova_observation_id(self, strategy_id: str, version_id: str, as_of: datetime) -> str:
        return f"obs-{strategy_id}-{version_id}-{int(as_of.timestamp())}"

    def construir_observacao(
        self,
        strategy_id: str,
        version_id: str,
        as_of: datetime,
        resultado: ResultadoExecucao,
        periodo_inicio: date,
        periodo_fim: date,
        baseline_retorno: Optional[float] = None,
        data_quality_flags: Optional[list[str]] = None,
        tags: Optional[list[str]] = None,
    ) -> MonitoringObservation:
        """Constrói uma observação a partir de um ResultadoExecucao."""
        equity = list(resultado.patrimonio_serie) if resultado.patrimonio_serie else [resultado.caixa_final]
        m = compute_window_metrics(
            retorno=resultado.caixa_final / resultado.capital_inicial - 1.0
            if resultado.capital_inicial > 0
            else 0.0,
            equity_curve=equity,
            num_operacoes=len(resultado.trade_ledger),
            custos=resultado.custos_total,
            trades_ganhadores=sum(1 for t in resultado.trade_ledger if t.pnl_realizado and t.pnl_realizado > 0),
            retorno_medio_trade=(
                sum(t.pnl_realizado or 0.0 for t in resultado.trade_ledger) / len(resultado.trade_ledger)
                if resultado.trade_ledger
                else 0.0
            ),
            exposicao=0.0,
            turnover=0.0,
            pnl_realizado=sum(t.pnl_realizado or 0.0 for t in resultado.trade_ledger),
            pnl_nao_realizado=0.0,
        )
        return MonitoringObservation(
            observation_id=self._nova_observation_id(strategy_id, version_id, as_of),
            strategy_id=strategy_id,
            version_id=version_id,
            as_of=as_of,
            periodo_inicio=periodo_inicio,
            periodo_fim=periodo_fim,
            retorno=m["retorno"],
            equity_curve=equity,
            num_operacoes=int(m["num_operacoes"]),
            exposicao=m["exposicao"],
            turnover=m["turnover"],
            custos=m["custos"],
            mdd=m["mdd"],
            sharpe=m["sharpe"],
            sortino=m["sortino"],
            calmar=m["calmar"],
            profit_factor=m["profit_factor"],
            pnl_realizado=m["pnl_realizado"],
            pnl_nao_realizado=m["pnl_nao_realizado"],
            baseline_retorno=baseline_retorno,
            sample_size=int(m["sample_size"]),
            data_quality_flags=data_quality_flags or [],
            tags=tags or [],
        )

    def avaliar(
        self,
        strategy_id: str,
        version_id: str,
        as_of: datetime,
        resultado: ResultadoExecucao,
        periodo_inicio: date,
        periodo_fim: date,
        baseline: Optional[MonitoringObservation] = None,
        data_quality_flags: Optional[list[str]] = None,
        auto_registrar: bool = False,
    ) -> tuple[StrategyHealthSnapshot, MonitoringObservation, tuple[MonitorAction, Optional[Any], Optional[Any]]]:
        """Executa o ciclo completo: observação → health check → decisões.

        Retorna (snapshot, observacao, (acao, promocao, rollback)).
        Se `auto_registrar`, persiste conhecimento no KnowledgeEngine.
        """
        observacao = self.construir_observacao(
            strategy_id=strategy_id,
            version_id=version_id,
            as_of=as_of,
            resultado=resultado,
            periodo_inicio=periodo_inicio,
            periodo_fim=periodo_fim,
            baseline_retorno=baseline.retorno if baseline else None,
            data_quality_flags=data_quality_flags,
        )
        self._observacoes.append(observacao)

        snapshot = avaliar_saude(
            observacao,
            baseline=baseline,
            config=self.config,
        )
        self._snapshots.append(snapshot)

        acao, promocao, rollback = self.decisoes.acao_recomendada_para_executar(
            strategy_id, snapshot, knowledge_engine=self.ke
        )

        if auto_registrar:
            self._registrar_conhecimento(observacao, snapshot, acao, promocao, rollback)

        return snapshot, observacao, (acao, promocao, rollback)

    def _registrar_conhecimento(
        self,
        observacao: MonitoringObservation,
        snapshot: StrategyHealthSnapshot,
        acao: MonitorAction,
        promocao: Optional[Any],
        rollback: Optional[Any],
    ) -> None:
        """Persist monitoring evidence in KnowledgeEngine (idempotent)."""
        ke = self.ke
        # Registra/garante estratégia
        rec = ke.buscar_estrategia(observacao.strategy_id)
        if rec is None:
            ke.registrar_estrategia(
                observacao.strategy_id,
                f"Estratégia monitorada {observacao.strategy_id}",
                "monitorada",
                ativo="",
                setor="",
            )
        # Registra versão se ainda não existe
        versao_num = int(observacao.version_id) if observacao.version_id.isdigit() else 0
        versao_existente = any(v.versao == versao_num for v in rec.versoes) if rec else False
        if not versao_existente and versao_num > 0:
            ke.registrar_versao(
                observacao.strategy_id,
                {"monitoramento": True},
                {"acao": acao.value, "status": snapshot.status.value},
                {
                    "sharpe": observacao.sharpe,
                    "mdd": observacao.mdd,
                    "retorno": observacao.retorno,
                    "num_operacoes": observacao.num_operacoes,
                },
                observacao.periodo_fim,
                origem="monitoring",
            )
        # Registra evidência como conhecimento
        ke._adicionar_conhecimento(
            strategy_id=observacao.strategy_id,
            versao_id=observacao.version_id,
            tipo="monitoramento",
            descricao=snapshot.observacoes_texto,
            origem_dados="strategy_monitor",
            observacoes=snapshot.observacoes_texto,
            tags=[snapshot.status.value, acao.value],
        )

    def listar_observacoes(self, strategy_id: Optional[str] = None) -> list[MonitoringObservation]:
        if strategy_id is None:
            return list(self._observacoes)
        return [o for o in self._observacoes if o.strategy_id == strategy_id]

    def listar_snapshots(self, strategy_id: Optional[str] = None) -> list[StrategyHealthSnapshot]:
        if strategy_id is None:
            return list(self._snapshots)
        return [s for s in self._snapshots if s.strategy_id == strategy_id]


__all__ = ["StrategyMonitorRunner"]
