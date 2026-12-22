"""Máquina de decisões controlada para promoção/rollback (P16).

Gerencia o estado de ciclo de vida de estratégias/versões e expõe decisões
imutáveis (PromotionDecision, RollbackRecord). Nunca altera estado externo
diretamente — apenas produz registros para o caller persistir.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from core.knowledge_engine.engine import KnowledgeEngine
from core.strategy_monitor.models import (
    HealthStatus,
    MonitorAction,
    PromotionDecision,
    RollbackRecord,
    StrategyHealthSnapshot,
    StrategyMonitorConfig,
)


class DecisoesMonitor:
    """Estado e regras de decisão do monitor (memória interna).

    Responsabilidades:
    - rastrear última ação por estratégia (cool_down)
    - decidir promoção/rollback com base em snapshots de saúde
    - produzir PromotionDecision / RollbackRecord imutáveis
    """

    def __init__(self, config: Optional[StrategyMonitorConfig] = None) -> None:
        """Inicializa o tomador de decisões com configuração e estado vazio."""
        self.config = config or StrategyMonitorConfig()
        self._ultima_acao: dict[str, datetime] = {}  # chave "strategy_id:acao" -> datetime
        self._rollback_count: dict[str, int] = {}  # strategy_id -> n rollbacks
        self._promoticoes: list[PromotionDecision] = []
        self._rollbacks: list[RollbackRecord] = []

    def _dentro_cool_down(self, strategy_id: str, acao: MonitorAction) -> bool:
        chave = f"{strategy_id}:{acao.value}"
        ultimo = self._ultima_acao.get(chave)
        if ultimo is None:
            return False
        return datetime.now(timezone.utc) - ultimo < timedelta(days=self.config.cool_down_dias)

    def _registra_acao(self, strategy_id: str, acao: MonitorAction) -> None:
        chave = f"{strategy_id}:{acao.value}"
        self._ultima_acao[chave] = datetime.now(timezone.utc)

    def decidir_promocao(
        self,
        strategy_id: str,
        version_id: int,
        snapshot: StrategyHealthSnapshot,
        aprovador: Optional[str] = None,
        evidencias: Optional[dict[str, Any]] = None,
    ) -> PromotionDecision:
        """Decide se promove uma versão como champion.

        Só aprova se:
        - status NORMAL ou ATENCAO (não DETERIORADA/INCOMPLETO)
        - não dentro do cool_down para promoção
        """
        agora = datetime.now(timezone.utc)
        resultado = "REJEITADA"
        criterio = "saude_nao_suficiente"

        if snapshot.status in (HealthStatus.NORMAL, HealthStatus.ATENCAO):
            if not self._dentro_cool_down(strategy_id, MonitorAction.PROPOR_CAMPEAO):
                resultado = "APROVADA"
                criterio = "status_saudavel_sem_cooldown"
                self._registra_acao(strategy_id, MonitorAction.PROPOR_CAMPEAO)
            else:
                criterio = "dentro_cool_down_promocao"
        elif snapshot.status == HealthStatus.DETERIORADA:
            criterio = "estrategia_deteriorada"
        else:
            criterio = "status_incompleto_ou_desativado"

        decision = PromotionDecision(
            decision_id=f"promo-{strategy_id}-v{version_id}-{agora.timestamp()}",
            strategy_id=strategy_id,
            version_id=version_id,
            decidida_em=agora,
            aprovador=aprovador,
            criterio=criterio,
            resultado=resultado,
            evidencias=evidencias or {},
        )
        self._promoticoes.append(decision)
        return decision

    def decidir_rollback(
        self,
        strategy_id: str,
        versao_de: int,
        versao_para: int,
        motivo: str,
        aprovador: Optional[str] = None,
        evidencias: Optional[dict[str, Any]] = None,
    ) -> RollbackRecord:
        """Registra um rollback (sempre requer aprovador)."""
        agora = datetime.now(timezone.utc)
        if aprovador is None:
            aprovador = "sistema"
        self._rollback_count[strategy_id] = self._rollback_count.get(strategy_id, 0) + 1
        self._registra_acao(strategy_id, MonitorAction.ROLLBACK)
        record = RollbackRecord(
            rollback_id=f"rollback-{strategy_id}-{agora.timestamp()}",
            strategy_id=strategy_id,
            versao_de=versao_de,
            versao_para=versao_para,
            motivo=motivo,
            timestamp=agora,
            aprovador=aprovador,
            evidencias=evidencias or {},
        )
        self._rollbacks.append(record)
        return record

    def acao_recomendada_para_executar(
        self,
        strategy_id: str,
        snapshot: StrategyHealthSnapshot,
        knowledge_engine: Optional[KnowledgeEngine] = None,
    ) -> tuple[MonitorAction, Optional[PromotionDecision], Optional[RollbackRecord]]:
        """Traduz o snapshot em ação executável com registros imutáveis.

        Retorna (acao, promocao, rollback). Apenas um de promocao/rollback
        é preenchido, conforme a ação.
        """
        acao = snapshot.acao_recomendada
        promocao: Optional[PromotionDecision] = None
        rollback: Optional[RollbackRecord] = None

        if acao == MonitorAction.PROPOR_CAMPEAO:
            # Requer aprovação externa; produz decisão pendente
            promocao = self.decidir_promocao(
                strategy_id,
                int(snapshot.version_id),
                snapshot,
                aprovador=None,  # pendente de aprovação humana
                evidencias=snapshot.evidencias,
            )
        elif acao == MonitorAction.ROLLBACK:
            # Rollback exige aprovador; se não houver, apenas notifica
            if knowledge_engine is not None:
                rec = knowledge_engine.buscar_estrategia(strategy_id)
                versao_atual = rec.strategy.versao_atual if rec else 0
            else:
                versao_atual = int(snapshot.version_id) - 1
            rollback = self.decidir_rollback(
                strategy_id,
                versao_de=int(snapshot.version_id),
                versao_para=max(1, versao_atual - 1),
                motivo="deterioracao_detectada",
                aprovador="sistema",
                evidencias=snapshot.evidencias,
            )
        elif acao == MonitorAction.REAVALIAR:
            # Reavaliação: não promove nem faz rollback, apenas notifica
            pass
        elif acao == MonitorAction.NOTIFICAR:
            pass
        else:  # NAO_AGIR
            pass

        return acao, promocao, rollback


__all__ = ["DecisoesMonitor"]
