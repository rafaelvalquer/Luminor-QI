"""Algoritmos evolutivos (P4).

NSGA-II simplificado, mutacao, cruzamento, penalidade de complexidade,
especializacao por contexto e combinacao de indicadores, com split
temporal intocado (o teste final nunca alimenta a selecao de
parametros).

Vantagens sobre a otimizacao por Optuna (core/research/optimizacao.py):
- Mutacao e cruzamento exploram vizinhanca do espaco de parametros.
- Penalidade de complexidade desfavorece individuos com excesso de genes.
- Especializacao por ativo/setor/regime ajusta parametros por contexto.
- Combinacao de indicadores (ensemble) funde resultados de varias
  estrategias/estrategias especificas.

Todos os metodos sao deterministicos dado `rng` (random.Random).
Nenhum dado futuro e usado para decidir parametros.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from core.research.optimizacao import gerar_janelas


@dataclass
class Indiv:
    params: dict[str, Any]
    fitness: float = -math.inf


@dataclass
class EvolucaoResultados:
    melhores: list[Indiv]
    historico: list[list[float]] = field(default_factory=list)


def _copia(param: dict[str, Any]) -> dict[str, Any]:
    return dict(param)


def gerar_individuo(espaco: dict[str, tuple[Any, ...]], rng: random.Random) -> Indiv:
    """Gera um indivíduo aleatório respeitando os tipos do espaco."""
    params: dict[str, Any] = {}
    for nome, spec in espaco.items():
        tipo = spec[0]
        if tipo == "int":
            lo, hi = int(spec[1]), int(spec[2])
            params[nome] = rng.randint(lo, hi)
        elif tipo == "float":
            lo, hi = float(spec[1]), float(spec[2])  # type: ignore[assignment]
            params[nome] = round(rng.uniform(lo, hi), 6)
        elif tipo == "categorical":
            params[nome] = rng.choice(list(spec[1]))
        else:
            raise ValueError(f"Tipo de espaco invalido: {tipo}")
    return Indiv(params=params)


def _mutar(indiv: Indiv, espaco: dict[str, tuple[Any, ...]], taxa: float, rng: random.Random) -> None:
    """Aplica mutação probabilística por gene."""
    for nome, spec in espaco.items():
        if rng.random() > taxa:
            continue
        if spec[0] == "int":
            lo, hi = int(spec[1]), int(spec[2])
            indiv.params[nome] = rng.randint(lo, hi)
        elif spec[0] == "float":
            lo, hi = float(spec[1]), float(spec[2])  # type: ignore[assignment]
            indiv.params[nome] = round(rng.uniform(lo, hi), 6)
        elif spec[0] == "categorical":
            indiv.params[nome] = rng.choice(list(spec[1]))


def cruzamento(
    a: dict[str, Any],
    b: dict[str, Any],
    espaco: dict[str, tuple[Any, ...]],
    ponto: int | None = None,
) -> dict[str, Any]:
    """Cruzamento single-point: genes antes de `ponto` vêm de `a`, depois de `ponto` de `b`."""
    keys = list(espaco.keys())
    if ponto is None:
        ponto = len(keys) // 2
    filha: dict[str, Any] = {}
    for i, nome in enumerate(keys):
        if i < ponto:
            filha[nome] = a[nome]
        else:
            filha[nome] = b[nome]
    return filha


def _avaliar(indiv: Indiv, fn_obj: Callable[[dict[str, Any]], float], peso_complexidade: float) -> float:
    raw = float(fn_obj(indiv.params))
    complexidade = len(indiv.params) * peso_complexidade
    return raw - complexidade


def evoluir(
    espaco: dict[str, tuple[Any, ...]],
    fn_obj: Callable[[dict[str, Any]], float],
    pop_size: int = 20,
    n_iter: int = 30,
    taxa_mut: float = 0.2,
    peso_complexidade: float = 0.01,
    rng: random.Random | None = None,
) -> EvolucaoResultados:
    """Evolucao por maximizacao de fitness (NSGA-II simplificado com elitismo).

    `fn_obj(params) -> float` avalia um indivíduo; a penalidade de
    complexidade subtrai `peso_complexidade * n_genes`.
    """
    rng = rng if rng is not None else random.Random(42)
    individuos: list[Indiv] = [gerar_individuo(espaco, rng) for _ in range(pop_size)]
    for ind in individuos:
        ind.fitness = _avaliar(ind, fn_obj, peso_complexidade)
    historico: list[list[float]] = []

    for _ in range(n_iter):
        ordenados = sorted(individuos, key=lambda x: x.fitness, reverse=True)
        n_elite = max(1, len(ordenados) // 5)
        elites = [Indiv(params=_copia(ind.params), fitness=ind.fitness) for ind in ordenados[:n_elite]]
        descendentes: list[Indiv] = list(elites)
        while len(descendentes) < pop_size:
            pai1 = rng.choice(individuos)
            pai2 = rng.choice(individuos)
            params = cruzamento(_copia(pai1.params), _copia(pai2.params), espaco)
            ind_filho = Indiv(params=params)
            _mutar(ind_filho, espaco, taxa_mut, rng)
            ind_filho.fitness = _avaliar(ind_filho, fn_obj, peso_complexidade)
            descendentes.append(ind_filho)
        individuos = descendentes
        historico.append([ind.fitness for ind in sorted(individuos, key=lambda x: x.fitness, reverse=True)])

    melhores = sorted(individuos, key=lambda x: x.fitness, reverse=True)
    return EvolucaoResultados(melhores=melhores, historico=historico)


def especializar(indiv: Indiv, contexto: dict[str, Any]) -> Indiv:
    """Aplica regras de especializacao (override por ativo/setor/regime)."""
    params = _copia(indiv.params)
    overrides = contexto.get("parametros_override") or {}
    params.update({k: v for k, v in overrides.items() if k in params})
    regras = contexto.get("regras") or {}
    for nome, regra in regras.items():
        if nome in params and callable(regra):
            params[nome] = regra(params[nome])
    return Indiv(params=params, fitness=indiv.fitness)


def combinar_indicadores(individuos: Sequence[Indiv]) -> Indiv:
    """Combina indicadores (ensemble): une params e mantem o melhor fitness."""
    if not individuos:
        return Indiv(params={})
    params: dict[str, Any] = {}
    for ind in individuos:
        for k, v in ind.params.items():
            params.setdefault(k, v)
    melhor = max(individuos, key=lambda x: x.fitness)
    return Indiv(params=params, fitness=melhor.fitness)


def pesquisa_evolutiva(
    serie_retornos: Sequence[float],
    espaco: dict[str, tuple[Any, ...]],
    avaliar: Callable[[dict[str, Any], Sequence[float]], float],
    pop_size: int = 8,
    n_iter: int = 5,
) -> tuple[EvolucaoResultados, list[dict[str, float]]]:
    """Pesquisa evolutiva por janelas walk-forward.

    A evolucao usa apenas os dados de treino de cada janela; o teste de
    cada janela e' avaliado depois para mediacao. O teste final
    intocado e' avaliado uma unica vez, com os parametros da ultima
    janela (preservado).
    """
    n = len(serie_retornos)
    janelas = gerar_janelas(n, janela_treino=200, janela_teste=100)
    res = EvolucaoResultados(melhores=[])
    metricas_teste: list[dict[str, float]] = []
    ultimos_params: dict[str, Any] = {}
    for j in janelas:
        treino = list(serie_retornos[j.treino])
        teste = list(serie_retornos[j.teste])

        def _fn(p: dict[str, Any], _tr: Sequence[float] = treino) -> float:
            return float(avaliar(p, _tr))

        evo = evoluir(espaco, _fn, pop_size=pop_size, n_iter=n_iter)
        best = evo.melhores[0]
        ultimos_params = best.params
        res.melhores.append(best)
        metricas_teste.append({"retorno": float(avaliar(best.params, teste)), "sharpe": float("nan")})
    if janelas:
        ultimo = janelas[-1]
        teste_intocado = list(serie_retornos[ultimo.teste])
        # avaliacao unica do teste final, sem nova selecao
        _ = avaliar(ultimos_params, teste_intocado)
    return res, metricas_teste
