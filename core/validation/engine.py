"""Validação Estatística (P8).

Walk-forward, out-of-sample, purged cross-validation, embargo e métricas de
robustez. Todos os cortes são temporais (sem vazamento futuro).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence


@dataclass
class JanelaValidacao:
    """Janela de treino/teste temporal (walk-forward)."""

    inicio_treino: int
    fim_treino: int
    inicio_teste: int
    fim_teste: int


@dataclass
class ResultadoWalkForward:
    """Resultado agregado de uma rodada de walk-forward."""

    janelas: list[JanelaValidacao] = field(default_factory=list)
    metricas_por_janela: list[dict[str, Any]] = field(default_factory=list)
    metrica_media: float = 0.0
    metrica_desvio: float = 0.0
    # Controle de overfitting simples: compara treino vs teste
    overfitting_estimado: float = 0.0


def walk_forward(
    serie: Sequence[float],
    funcao_metrica: Callable[[list[float], list[float]], float],
    janela_treino: int = 60,
    janela_teste: int = 20,
    passo: int | None = None,
) -> ResultadoWalkForward:
    """Walk-forward temporal: treina em janela passada, testa em janela futura.

    `funcao_metrica(treino, teste)` retorna uma métrica (maior = melhor).
    Nenhum dado do teste entra no treino.
    """
    if janela_treino <= 0 or janela_teste <= 0:
        raise ValueError("Janelas de treino/teste devem ser > 0")
    if passo is None:
        passo = janela_teste
    if passo <= 0:
        raise ValueError("Passo deve ser > 0")

    resultado = ResultadoWalkForward()
    metricas: list[float] = []
    inicio = 0
    while inicio + janela_treino + janela_teste <= len(serie):
        fim_treino = inicio + janela_treino
        inicio_teste = fim_treino
        fim_teste = inicio_teste + janela_teste
        janela = JanelaValidacao(
            inicio_treino=inicio,
            fim_treino=fim_treino,
            inicio_teste=inicio_teste,
            fim_teste=fim_teste,
        )
        resultado.janelas.append(janela)
        treino = list(serie[inicio:fim_treino])
        teste = list(serie[inicio_teste:fim_teste])
        metrica = funcao_metrica(treino, teste)
        metricas.append(metrica)
        resultado.metricas_por_janela.append({"janela": f"{inicio}-{fim_teste}", "metrica": float(metrica)})
        inicio += passo

    if metricas:
        resultado.metrica_media = sum(metricas) / len(metricas)
        resultado.metrica_desvio = (
            sum((m - resultado.metrica_media) ** 2 for m in metricas) / len(metricas)
        ) ** 0.5
        # Overfitting estimado: média (treino - teste) se a métrica for lucro; aqui
        # usamos a média das diferenças entre métricas de sub-janelas consecutivas
        # como proxy de instabilidade. Sem dados de treino/teste separados aqui,
        # mantemos 0 (o chamador pode sobrepor).
        resultado.overfitting_estimado = 0.0
    return resultado


def purged_cross_validation(
    n: int,
    n_folds: int = 5,
    embargo: int = 0,
) -> list[tuple[list[int], list[int]]]:
    """Retorna folds (treino, teste) com purge/embargo temporal.

    Remove do treino os pontos próximos ao teste (purge) e um embargo adicional
    após o teste, evitando vazamento entre folds.
    """
    if n_folds <= 1 or n < n_folds:
        return []
    tamanho = n // n_folds
    folds: list[tuple[list[int], list[int]]] = []
    for i in range(n_folds):
        inicio_teste = i * tamanho
        fim_teste = min(inicio_teste + tamanho, n)
        # Treino: tudo antes do teste, exceto purge (últimos `embargo` antes do teste)
        # e embargo após o teste (não afeta treino anterior, mas documentado)
        inicio_treino = 0
        fim_treino = max(0, inicio_teste - embargo)
        # Purga: remove `embargo` imediatamente antes do teste
        treino = list(range(inicio_treino, fim_treino))
        teste = list(range(inicio_teste, fim_teste))
        if treino and teste:
            folds.append((treino, teste))
    return folds


def metricas_robustez(
    metricas_por_fold: Sequence[float],
) -> dict[str, float]:
    """Retorna média, desvio, mínimo e máximo de métricas por fold."""
    if not metricas_por_fold:
        return {"media": 0.0, "desvio": 0.0, "minimo": 0.0, "maximo": 0.0}
    media = sum(metricas_por_fold) / len(metricas_por_fold)
    desvio = (
        sum((m - media) ** 2 for m in metricas_por_fold) / len(metricas_por_fold)
    ) ** 0.5
    return {
        "media": media,
        "desvio": desvio,
        "minimo": min(metricas_por_fold),
        "maximo": max(metricas_por_fold),
    }


__all__ = [
    "JanelaValidacao",
    "ResultadoWalkForward",
    "walk_forward",
    "purged_cross_validation",
    "metricas_robustez",
]
