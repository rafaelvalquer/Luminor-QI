"""APM Lab — Adaptive Position Management (V7.3).

Exporta politicas (scale-out/trailing/breakeven/recovery), o GestorAPM (acopla ao
MotorExecucao via gestor=) e metricas (MFE/MAE, eficiencia de saida, ciclo de vida).
"""
from .policies import (APMConfig, ScaleOutPolicy, TrailingStopPolicy,
    BreakEvenPolicy, CapitalRecoveryPolicy, GestorAPM)
from .metrics import (MFE_MAE, tracker_mfe_mae, capturado_favoravel,
    ganho_maximo_devolvido, resumo_operacoes, eficiencia_saida, estados_ciclo_vida,
    EstatisticaOperacao)
from .ca_integration import (PosicaoCA, ajustar_niveis_evento, evento_afeta_decisao_passada)

__all__ = [
    "APMConfig", "ScaleOutPolicy", "TrailingStopPolicy", "BreakEvenPolicy",
    "CapitalRecoveryPolicy", "GestorAPM", "MFE_MAE", "tracker_mfe_mae",
    "capturado_favoravel", "ganho_maximo_devolvido", "resumo_operacoes",
    "eficiencia_saida", "estados_ciclo_vida", "EstatisticaOperacao",
    "PosicaoCA", "ajustar_niveis_evento", "evento_afeta_decisao_passada",
]
