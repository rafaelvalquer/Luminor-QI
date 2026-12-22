"""Avaliação de saúde de estratégia/versão e ação recomendada (P16).

Combina observações recentes com sinais de deterioração e produz um
StrategyHealthSnapshot com status e ação recomendada. Nunca executa
ação sozinho — apenas recomenda.
"""

from __future__ import annotations

from typing import Optional

from core.strategy_monitor.detection import detectar_deterioracao, ha_deterioracao_significativa
from core.strategy_monitor.models import (
    HealthStatus,
    MonitorAction,
    MonitoringObservation,
    Severidade,
    StrategyHealthSnapshot,
    StrategyMonitorConfig,
)


def _status_para_score(status: HealthStatus) -> float:
    return {
        HealthStatus.NORMAL: 1.0,
        HealthStatus.ATENCAO: 0.6,
        HealthStatus.DETERIORADA: 0.2,
        HealthStatus.INCOMPLETO: 0.0,
        HealthStatus.DESATIVADA: 0.0,
    }[status]


def avaliar_saude(
    observacao: MonitoringObservation,
    baseline: Optional[MonitoringObservation] = None,
    config: Optional[StrategyMonitorConfig] = None,
    acoes_recentes: Optional[list[str]] = None,
) -> StrategyHealthSnapshot:
    """Avalia a saúde de uma estratégia/versão a partir de uma observação.

    Regras de decisão (conservadoras):
    - INCOMPLETO: amostra insuficiente ou dados com PIT violation → NAO_AGIR (aguardar)
    - DETERIORADA: sinal crítico (drawdown, sharpe muito baixo, PIT violation) → ROLLBACK ou REAVALIAR
    - ATENCAO: sinal médio (sharpe abaixo do mínimo, hit rate baixo) → NOTIFICAR
    - NORMAL: sem sinais → NAO_AGIR
    """
    cfg = config or StrategyMonitorConfig()
    sinais = detectar_deterioracao(observacao, baseline=baseline, config=cfg)
    significativas = ha_deterioracao_significativa(sinais, config=cfg)

    # Data quality crítica: PIT violation ou amostra insuficiente → INCOMPLETO
    tem_pit = any(s.tipo == "data_quality_pit_violation" for s in sinais)
    tem_amostra = any(s.tipo == "amostra_insuficiente" for s in sinais)

    if tem_pit or tem_amostra:
        status = HealthStatus.INCOMPLETO
        acao = MonitorAction.NAO_AGIR
    elif tem_pit and significativas:
        status = HealthStatus.DETERIORADA
        acao = MonitorAction.ROLLBACK
    elif significativas:
        # Tem sinal alto/critico → deteriorada
        status = HealthStatus.DETERIORADA
        # Decide entre ROLLBACK e REAVALIAR com base na severidade
        tem_critico = any(s.severidade == Severidade.CRITICA for s in sinais)
        if tem_critico:
            acao = MonitorAction.ROLLBACK
        else:
            acao = MonitorAction.REAVALIAR
    elif any(s.severidade == Severidade.MEDIA for s in sinais):
        status = HealthStatus.ATENCAO
        acao = MonitorAction.NOTIFICAR
    else:
        status = HealthStatus.NORMAL
        acao = MonitorAction.NAO_AGIR

    # Histerese: se ação recente do mesmo tipo existe dentro do cool_down, não repete
    # (simplificado: apenas registra; o runner controla o cool_down)
    _ = acoes_recentes  # reservado para controle de flapping no runner

    score = _status_para_score(status)
    if observacao.sharpe > 0:
        score = min(score, max(0.0, observacao.sharpe / 2.0))

    return StrategyHealthSnapshot(
        snapshot_id=f"snap-{observacao.strategy_id}-{observacao.version_id}-{int(observacao.as_of.timestamp())}",
        strategy_id=observacao.strategy_id,
        version_id=observacao.version_id,
        as_of=observacao.as_of,
        status=status,
        score=score,
        acao_recomendada=acao,
        sinais=sinais,
        observacoes_recentes=[observacao.observation_id],
        evidencias={
            "retorno": observacao.retorno,
            "mdd": observacao.mdd,
            "sharpe": observacao.sharpe,
            "num_operacoes": observacao.num_operacoes,
            "sample_size": observacao.sample_size,
            "baseline_retorno": observacao.baseline_retorno,
        },
        observacoes_texto=(
            f"Estratégia {observacao.strategy_id} v{observacao.version_id}: "
            f"status={status.value}, sharpe={observacao.sharpe:.3f}, "
            f"mdd={observacao.mdd:.1%}, ops={observacao.num_operacoes}"
        ),
    )


__all__ = ["avaliar_saude", "_status_para_score"]
