"""Modelos de dados do Probability Engine (P10).

Probabilidades calibradas e testadas fora da amostra.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ProbabilidadeValorizacao:
    """Probabilidade de valorização ou desvalorização de um ativo."""

    ativo: str
    data_referencia: str
    prob_valorizacao: float  # P(retorno > 0) em [0, 1]
    prob_desvalorizacao: float  # P(retorno < 0) em [0, 1]
    prob_estavel: float  # P(retorno ≈ 0) em [0, 1]
    metodo: str = "empirica"
    observacoes: str = ""


@dataclass
class EstatisticasRetorno:
    """Estatísticas descritivas de retornos."""

    media: float
    mediana: float
    desvio: float
    minimo: float
    maximo: float
    quantil_5: float
    quantil_25: float
    quantil_75: float
    quantil_95: float
    assimetria: float
    curtose: float


@dataclass
class ProbabilidadeAlvoStop:
    """Probabilidade de atingir alvo ou stop em um horizonte (primeira passagem).

    Para operação comprada: se o stop for atingido primeiro, encerra; se o alvo
    for atingido primeiro, encerra; se nenhum, encerra por horizonte. As três
    probabilidades são mutuamente exclusivas e somam 1.
    """

    ativo: str
    horizonte_dias: int
    preco_atual: float
    alvo: float | None = None
    stop: float | None = None
    prob_atingir_alvo: float = 0.0  # P(alvo antes do stop e antes do fim) — primeira passagem
    prob_atingir_stop: float = 0.0  # P(stop antes do alvo e antes do fim)
    prob_ninghum: float = 0.0  # P(nenhuma barreira no horizonte)
    metodo: str = "monte_carlo"
    n_simulacoes: int = 0
    # Intervalos de confiança 95% (Wald) para cada probabilidade
    ic_alvo: tuple[float, float] | None = None
    ic_stop: tuple[float, float] | None = None
    ic_ninghum: tuple[float, float] | None = None
    # Probabilidades de "toque em qualquer momento" (não exclusivas), para referência
    prob_toque_alvo_qualquer: float | None = None
    prob_toque_stop_qualquer: float | None = None


@dataclass
class ClassificacaoBinaria:
    """Resultado de classificação binária (regressão logística)."""

    ativo: str
    data_referencia: str
    prob_classe_1: float  # P(classe=1 | features) em [0, 1]
    classe_predita: int  # 0 ou 1
    features: dict[str, float] = field(default_factory=dict)
    coeficientes: dict[str, float] = field(default_factory=dict)
    intercepto: float = 0.0


@dataclass
class CalibracaoProbabilistica:
    """Métricas de calibração de probabilidades (Brier Score, Log Loss)."""

    n_observacoes: int
    brier_score: float  # menor = melhor
    log_loss: float  # menor = melhor
    confiabilidade_media: float  # erro de calibração médio
    resolucao: float  # capacidade de discriminar outcomes
    incerteza: float  # incerteza inerente dos outcomes


@dataclass
class ResultadoForaAmostra:
    """Resultado de validação fora da amostra."""

    n_treino: int
    n_teste: int
    acuracia: float
    precisao: float
    recall: float
    f1_score: float
    auc_roc: float | None = None
    brier_score: float | None = None
    log_loss: float | None = None


__all__ = [
    "ProbabilidadeValorizacao",
    "EstatisticasRetorno",
    "ProbabilidadeAlvoStop",
    "ClassificacaoBinaria",
    "CalibracaoProbabilistica",
    "ResultadoForaAmostra",
]
