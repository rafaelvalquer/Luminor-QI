"""Módulo Strategy Monitor (P16 — Aprendizado Contínuo).

Monitora desempenho de estratégias/versões, detecta deterioração com
guardrails estatísticos, suporta rollback e decisões controladas de
promoção/rejeição. Toda observação é point-in-time e auditável.
"""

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
    DeterioracaoSignal,
    HealthStatus,
    MonitorAction,
    MonitoringObservation,
    PromotionDecision,
    RollbackRecord,
    Severidade,
    StrategyHealthSnapshot,
    StrategyMonitorConfig,
)
from core.strategy_monitor.runner import StrategyMonitorRunner

__all__ = [
    "DecisoesMonitor",
    "detectar_deterioracao",
    "ha_deterioracao_significativa",
    "avaliar_saude",
    "compute_window_metrics",
    "expectancy",
    "hit_rate",
    "max_drawdown",
    "profit_factor",
    "sharpe_ratio",
    "DeterioracaoSignal",
    "HealthStatus",
    "MonitorAction",
    "MonitoringObservation",
    "PromotionDecision",
    "RollbackRecord",
    "Severidade",
    "StrategyHealthSnapshot",
    "StrategyMonitorConfig",
    "StrategyMonitorRunner",
]
