"""Módulo Strategy Monitor (P16 — Aprendizado Contínuo).

Monitora desempenho de estratégias/versões ao longo do tempo, detecta
deterioração com guardrails estatísticos, suporta rollback e decisões
controladas de promoção/rejeição. Toda observação e decisão é imutável
e auditável (point-in-time).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Any, Optional


class HealthStatus(str, Enum):
    """Status de saúde de uma estratégia/versão."""

    NORMAL = "normal"
    ATENCAO = "atencao"
    DETERIORADA = "deteriorada"
    INCOMPLETO = "incompleto"
    DESATIVADA = "desativada"


class MonitorAction(str, Enum):
    """Ação recomendada pelo monitor (nunca executa sozinho)."""

    NAO_AGIR = "nao_agir"
    NOTIFICAR = "notificar"
    REAVALIAR = "reavaliar"
    PROPOR_CAMPEAO = "propor_campeao"
    ROLLBACK = "rollback"


class Severidade(str, Enum):
    BAIXA = "baixa"
    MEDIA = "media"
    ALTA = "alta"
    CRITICA = "critica"


@dataclass
class DeterioracaoSignal:
    """Sinal de deterioração estatístico."""

    tipo: str  # ex: "sharpe_baixo", "drawdown_excedido", "hit_rate_baixo", "stale_data"
    severidade: Severidade
    descricao: str
    metrica_atual: float
    metrica_baseline: Optional[float] = None
    limite: Optional[float] = None
    p_valor: Optional[float] = None
    periodo_inicio: Optional[date] = None
    periodo_fim: Optional[date] = None


@dataclass
class MonitoringObservation:
    """Observação imutável de desempenho de uma estratégia/versão num período."""

    observation_id: str
    strategy_id: str
    version_id: str
    as_of: datetime
    periodo_inicio: date
    periodo_fim: date
    retorno: float  # retorno líquido do período
    equity_curve: list[float] = field(default_factory=list)  # inclui capital_inicial
    num_operacoes: int = 0
    exposicao: float = 0.0
    turnover: float = 0.0
    custos: float = 0.0
    mdd: float = 0.0
    sharpe: float = 0.0
    sortino: float = 0.0
    calmar: float = 0.0
    profit_factor: float = 0.0
    pnl_realizado: float = 0.0
    pnl_nao_realizado: float = 0.0
    baseline_retorno: Optional[float] = None
    sample_size: int = 0
    data_quality_flags: list[str] = field(default_factory=list)  # ex: "gap", "stale", "pit_violation"
    tags: list[str] = field(default_factory=list)


@dataclass
class StrategyHealthSnapshot:
    """Foto de saúde de uma estratégia/versão num instante."""

    snapshot_id: str
    strategy_id: str
    version_id: str
    as_of: datetime
    status: HealthStatus
    score: float  # 0..1 (1 = saudável)
    acao_recomendada: MonitorAction
    sinais: list[DeterioracaoSignal] = field(default_factory=list)
    observacoes_recentes: list[str] = field(default_factory=list)  # ids de observações usadas
    evidencias: dict[str, Any] = field(default_factory=dict)
    observacoes_texto: str = ""


@dataclass
class RollbackRecord:
    """Registro de rollback (imutável, auditável)."""

    rollback_id: str
    strategy_id: str
    versao_de: int
    versao_para: int
    motivo: str
    timestamp: datetime
    evidencias: dict[str, Any] = field(default_factory=dict)
    aprovador: Optional[str] = None


@dataclass
class PromotionDecision:
    """Decisão de promoção/rejeição (imutável, auditável)."""

    decision_id: str
    strategy_id: str
    version_id: int
    decidida_em: datetime
    aprovador: Optional[str]
    criterio: str
    resultado: str  # "APROVADA" | "REJEITADA"
    evidencias: dict[str, Any] = field(default_factory=dict)


@dataclass
class StrategyMonitorConfig:
    """Configuração do monitor de estratégias."""

    min_sample_size: int = 30  # mínimo de observações para avaliar
    cool_down_dias: int = 7  # mínimo entre ações de mesmo tipo
    hysteresis_pontos: float = 0.1  # histerese para evitar flapping
    sharpe_minimo: float = 0.5
    drawdown_maximo: float = 0.20  # 20%
    hit_rate_minimo: float = 0.35
    turnover_maximo: float = 2.0
    p_valor_limite: float = 0.05
    max_acoes_por_janela: int = 3  # kill-switch: max ações em janela de cool_down


__all__ = [
    "HealthStatus",
    "MonitorAction",
    "Severidade",
    "DeterioracaoSignal",
    "MonitoringObservation",
    "StrategyHealthSnapshot",
    "RollbackRecord",
    "PromotionDecision",
    "StrategyMonitorConfig",
]
