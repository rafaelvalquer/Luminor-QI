"""Módulo de Programação Genética e Regressão Simbólica (V6 — Fase 6).

Implementa genetic programming para descoberta de expressões matemáticas
a partir de dados de mercado. Usa operadores aritméticos e lógicos para
construir expressões simbólicas que maximizam a correlação com o alvo.

Referências:
- Koza (1992): Genetic Programming
- Schmidt & Lipson (2009): Distilling Free-Form Natural Laws
- Deb et al. (2002): NSGA-II
"""
from __future__ import annotations

import copy
import math
import random
from typing import Any

import numpy as np

# Operadores disponíveis
OPERADORES = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "mul": lambda a, b: a * b,
    "div": lambda a, b: a / (b + 1e-10),
    "abs": lambda a: np.abs(a),
    "sqrt": lambda a: np.sqrt(np.abs(a)),
    "log": lambda a: np.log(np.abs(a) + 1e-10),
    "neg": lambda a: -a,
    "max": lambda a, b: np.maximum(a, b),
    "min": lambda a, b: np.minimum(a, b),
}


class No:
    """Nó de uma árvore de expressão (GP)."""

    def __init__(self, tipo: str, valor: Any = None, esquerda=None, direita=None):
        self.tipo = tipo
        self.valor = valor
        self.esquerda = esquerda
        self.direita = direita

    def avaliar(self, dados: dict[str, np.ndarray]) -> np.ndarray:
        if self.tipo == "var":
            return np.asarray(dados.get(self.valor, np.zeros(1)), dtype=float)
        elif self.tipo == "const":
            arr = next(iter(dados.values()))
            return np.full(len(arr), self.valor, dtype=float)
        elif self.tipo == "op":
            op = OPERADORES.get(self.valor)
            if op is None:
                arr = next(iter(dados.values()))
                return np.zeros(len(arr))
            if self.valor in ("abs", "sqrt", "log", "neg"):
                esq = self.esquerda.avaliar(dados) if self.esquerda else np.zeros(1)
                return op(esq)
            else:
                esq = self.esquerda.avaliar(dados) if self.esquerda else np.zeros(1)
                dir_ = self.direita.avaliar(dados) if self.direita else np.zeros(1)
                n = min(len(esq), len(dir_))
                return op(esq[:n], dir_[:n])
        arr = next(iter(dados.values()))
        return np.zeros(len(arr))

    def complexidade(self) -> int:
        c = 1
        if self.esquerda:
            c += self.esquerda.complexidade()
        if self.direita:
            c += self.direita.complexidade()
        return c

    def __str__(self) -> str:
        if self.tipo == "var":
            return str(self.valor)
        elif self.tipo == "const":
            return f"{self.valor:.3f}"
        elif self.tipo == "op":
            if self.valor in ("abs", "sqrt", "log", "neg"):
                return f"{self.valor}({self.esquerda})"
            else:
                return f"({self.esquerda} {self.valor} {self.direita})"
        return "?"


def gerar_arvore_aleatoria(
    variaveis: list[str],
    profundidade: int,
    rng: random.Random,
    prob_const: float = 0.2,
    const_range: tuple[float, float] = (-2.0, 2.0),
) -> No:
    if profundidade <= 0 or (profundidade <= 2 and rng.random() < 0.4):
        if rng.random() < prob_const:
            return No("const", rng.uniform(*const_range))
        else:
            return No("var", rng.choice(variaveis))

    op_unario = rng.random() < 0.3
    if op_unario:
        op = rng.choice(["abs", "sqrt", "log", "neg"])
        esq = gerar_arvore_aleatoria(variaveis, profundidade - 1, rng, prob_const, const_range)
        return No("op", op, esquerda=esq)
    else:
        op = rng.choice(["add", "sub", "mul", "div", "max", "min"])
        esq = gerar_arvore_aleatoria(variaveis, profundidade - 1, rng, prob_const, const_range)
        dir_ = gerar_arvore_aleatoria(variaveis, profundidade - 1, rng, prob_const, const_range)
        return No("op", op, esquerda=esq, direita=dir_)


def mutar_arvore(no: No, variaveis: list[str], rng: random.Random, taxa: float = 0.1) -> No:
    if rng.random() < taxa:
        return gerar_arvore_aleatoria(variaveis, 2, rng)
    if no.esquerda:
        no.esquerda = mutar_arvore(no.esquerda, variaveis, rng, taxa)
    if no.direita:
        no.direita = mutar_arvore(no.direita, variaveis, rng, taxa)
    return no


def _coletar_nos(no: No) -> list[No]:
    """Coleta todos os nos da arvore (incluindo raiz)."""
    nos = [no]
    if no.esquerda is not None:
        nos.extend(_coletar_nos(no.esquerda))
    if no.direita is not None:
        nos.extend(_coletar_nos(no.direita))
    return nos


def _profundidade(no: No) -> int:
    if no is None:
        return 0
    esq = _profundidade(no.esquerda) if no.esquerda is not None else 0
    dir_ = _profundidade(no.direita) if no.direita is not None else 0
    return 1 + max(esq, dir_)


def _substituir(no_pai: No, alvo: No, novo: No) -> bool:
    """Substitui o no alvo por novo na subarvore de no_pai. Retorna True se feito."""
    if no_pai.esquerda is alvo:
        no_pai.esquerda = novo
        return True
    if no_pai.direita is alvo:
        no_pai.direita = novo
        return True
    if no_pai.esquerda is not None and _substituir(no_pai.esquerda, alvo, novo):
        return True
    if no_pai.direita is not None and _substituir(no_pai.direita, alvo, novo):
        return True
    return False


def cruzar_arvores(a: No, b: No, rng: random.Random, max_prof: int = 6) -> tuple[No, No]:
    filho1 = copy.deepcopy(a)
    filho2 = copy.deepcopy(b)

    nos1 = _coletar_nos(filho1)
    nos2 = _coletar_nos(filho2)

    # Seleciona subarvores para troca
    alvo1 = rng.choice(nos1)
    alvo2 = rng.choice(nos2)

    # Protecao: nao trocar a raiz inteira se resultar em profundidade excessiva
    sub1 = copy.deepcopy(alvo1)
    sub2 = copy.deepcopy(alvo2)

    if _profundidade(sub2) + (_profundidade(filho1) - _profundidade(alvo1)) > max_prof:
        # Nao troca; apenas muta constante
        pass
    else:
        # Tenta substituir alvo1 por sub2 em filho1
        if alvo1 is filho1:
            filho1 = sub2
        else:
            # encontra pai
            _substituir(filho1, alvo1, sub2)

    if _profundidade(sub1) + (_profundidade(filho2) - _profundidade(alvo2)) > max_prof:
        pass
    else:
        if alvo2 is filho2:
            filho2 = sub1
        else:
            _substituir(filho2, alvo2, sub1)

    # Mutacao de constantes
    for no in _coletar_nos(filho1):
        if no.tipo == "const" and rng.random() < 0.3:
            no.valor += rng.uniform(-0.5, 0.5)
    for no in _coletar_nos(filho2):
        if no.tipo == "const" and rng.random() < 0.3:
            no.valor += rng.uniform(-0.5, 0.5)

    return filho1, filho2


def avaliar_expressao(
    arvore: No, dados: dict[str, np.ndarray], alvo: np.ndarray
) -> dict[str, float]:
    try:
        pred = arvore.avaliar(dados)
        n = min(len(pred), len(alvo))
        pred = pred[:n]
        alvo_ = alvo[:n]
        if np.std(pred) == 0 or np.std(alvo_) == 0:
            return {"correlacao": 0.0, "mse": float("inf"), "complexidade": arvore.complexidade(), "fitness": -1.0}
        corr = float(np.corrcoef(pred, alvo_)[0, 1])
        if not np.isfinite(corr):
            corr = 0.0
        mse = float(np.mean((pred - alvo_) ** 2))
        fitness = abs(corr) - 0.01 * arvore.complexidade()
        return {
            "correlacao": corr,
            "mse": mse,
            "complexidade": arvore.complexidade(),
            "fitness": fitness,
        }
    except Exception:
        return {"correlacao": 0.0, "mse": float("inf"), "complexidade": arvore.complexidade(), "fitness": -1.0}


def pesquisa_genetica(
    dados: dict[str, np.ndarray],
    alvo: np.ndarray,
    variaveis: list[str],
    pop_size: int = 50,
    geracoes: int = 20,
    profundidade_max: int = 4,
    semilla: int = 42,
) -> dict[str, Any]:
    rng = random.Random(semilla)
    np.random.seed(semilla)

    populacao = [gerar_arvore_aleatoria(variaveis, profundidade_max, rng) for _ in range(pop_size)]

    historico = []
    melhor_global = None
    melhor_fitness = -float("inf")

    for gen in range(geracoes):
        avaliados = []
        for arvore in populacao:
            res = avaliar_expressao(arvore, dados, alvo)
            avaliados.append((arvore, res))
            fit = res.get("fitness", -1.0)
            if fit is None:
                fit = -1.0
            if fit > melhor_fitness:
                melhor_fitness = fit
                melhor_global = arvore

        avaliados.sort(key=lambda x: x[1].get("fitness", -1.0) or -1.0, reverse=True)

        nova_pop = []
        n_elite = max(1, pop_size // 10)
        for i in range(n_elite):
            nova_pop.append(avaliados[i][0])

        while len(nova_pop) < pop_size:
            i1, i2 = rng.randrange(len(avaliados)), rng.randrange(len(avaliados))
            f1 = avaliados[i1][1].get("fitness", -1.0) or -1.0
            f2 = avaliados[i2][1].get("fitness", -1.0) or -1.0
            pai1 = avaliados[i1][0] if f1 > f2 else avaliados[i2][0]

            i3, i4 = rng.randrange(len(avaliados)), rng.randrange(len(avaliados))
            f3 = avaliados[i3][1].get("fitness", -1.0) or -1.0
            f4 = avaliados[i4][1].get("fitness", -1.0) or -1.0
            pai2 = avaliados[i3][0] if f3 > f4 else avaliados[i4][0]

            filho1, filho2 = cruzar_arvores(pai1, pai2, rng)
            filho1 = mutar_arvore(filho1, variaveis, rng, taxa=0.1)
            filho2 = mutar_arvore(filho2, variaveis, rng, taxa=0.1)

            if filho1.complexidade() > 30:
                filho1 = gerar_arvore_aleatoria(variaveis, 2, rng)
            if filho2.complexidade() > 30:
                filho2 = gerar_arvore_aleatoria(variaveis, 2, rng)

            nova_pop.append(filho1)
            if len(nova_pop) < pop_size:
                nova_pop.append(filho2)

        populacao = nova_pop[:pop_size]

        melhor_gen = avaliados[0]
        historico.append({
            "geracao": gen + 1,
            "melhor_fitness": melhor_gen[1].get("fitness", -1.0),
            "melhor_correlacao": melhor_gen[1].get("correlacao", 0.0),
            "melhor_complexidade": melhor_gen[1].get("complexidade", 0),
            "melhor_expressao": str(melhor_gen[0]),
        })

    melhor_res = avaliar_expressao(melhor_global, dados, alvo)

    return {
        "melhor_expressao": str(melhor_global),
        "melhor_arvore": copy.deepcopy(melhor_global),
        "melhor_correlacao": melhor_res["correlacao"],
        "melhor_mse": melhor_res["mse"],
        "melhor_complexidade": melhor_res["complexidade"],
        "melhor_fitness": melhor_res["fitness"],
        "historico": historico,
        "pop_size": pop_size,
        "geracoes": geracoes,
        "profundidade_max": profundidade_max,
        "n_variaveis": len(variaveis),
    }
