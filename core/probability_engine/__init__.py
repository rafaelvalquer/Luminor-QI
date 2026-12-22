"""Módulo Probability Engine (P10).

Probabilidades calibradas e testadas fora da amostra.
"""

from core.probability_engine.engine import (
    RegressaoLogistica,
    brier_score,
    calibracao_probabilistica,
    classificar_direcao,
    estatisticas_retorno,
    log_loss,
    probabilidade_alvo_stop,
    probabilidade_valorizacao,
    validacao_fora_amostra,
)
from core.probability_engine.models import (
    CalibracaoProbabilistica,
    ClassificacaoBinaria,
    EstatisticasRetorno,
    ProbabilidadeAlvoStop,
    ProbabilidadeValorizacao,
    ResultadoForaAmostra,
)

__all__ = [
    "ProbabilidadeValorizacao",
    "EstatisticasRetorno",
    "ProbabilidadeAlvoStop",
    "ClassificacaoBinaria",
    "CalibracaoProbabilistica",
    "ResultadoForaAmostra",
    "probabilidade_valorizacao",
    "estatisticas_retorno",
    "probabilidade_alvo_stop",
    "RegressaoLogistica",
    "classificar_direcao",
    "brier_score",
    "log_loss",
    "calibracao_probabilistica",
    "validacao_fora_amostra",
]
