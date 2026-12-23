"""Testes para core/research/programacao_genetica.py (V6 — Fase 6)."""
from __future__ import annotations

import random

import numpy as np
import pytest

from core.research.programacao_genetica import (
    No,
    avaliar_expressao,
    cruzar_arvores,
    gerar_arvore_aleatoria,
    mutar_arvore,
    pesquisa_genetica,
)


def test_no_variavel():
    no = No("var", "x")
    dados = {"x": np.array([1.0, 2.0, 3.0])}
    res = no.avaliar(dados)
    assert np.array_equal(res, np.array([1.0, 2.0, 3.0]))


def test_no_constante():
    no = No("const", 5.0)
    dados = {"x": np.array([1.0, 2.0, 3.0])}
    res = no.avaliar(dados)
    assert np.allclose(res, 5.0)


def test_no_operador_add():
    esq = No("var", "x")
    dir_ = No("var", "y")
    no = No("op", "add", esquerda=esq, direita=dir_)
    dados = {"x": np.array([1.0, 2.0]), "y": np.array([3.0, 4.0])}
    res = no.avaliar(dados)
    assert np.array_equal(res, np.array([4.0, 6.0]))


def test_no_str():
    no = No("var", "x")
    assert str(no) == "x"


def test_complexidade():
    esq = No("var", "x")
    dir_ = No("var", "y")
    no = No("op", "add", esquerda=esq, direita=dir_)
    assert no.complexidade() == 3


def test_gerar_arvore_aleatoria():
    rng = random.Random(42)
    arvore = gerar_arvore_aleatoria(["x", "y"], 3, rng)
    assert arvore is not None
    assert arvore.complexidade() > 0


def test_avaliar_expressao():
    esq = No("var", "x")
    arvore = No("op", "mul", esquerda=esq, direita=No("const", 2.0))
    dados = {"x": np.array([1.0, 2.0, 3.0, 4.0, 5.0])}
    alvo = np.array([2.0, 4.0, 6.0, 8.0, 10.0])
    res = avaliar_expressao(arvore, dados, alvo)
    assert "correlacao" in res
    assert "fitness" in res
    assert res["correlacao"] > 0.99


def test_pesquisa_genetica_basica():
    rng = np.random.default_rng(42)
    x = rng.normal(0, 1, size=100)
    y = 2 * x + 1  # relação linear simples
    dados = {"x": x}
    res = pesquisa_genetica(dados, y, ["x"], pop_size=20, geracoes=5, semilla=42)
    assert "melhor_expressao" in res
    assert "melhor_correlacao" in res
    assert res["melhor_correlacao"] > 0.9
    assert len(res["historico"]) == 5


def test_pesquisa_genetica_multivariavel():
    rng = np.random.default_rng(42)
    x = rng.normal(0, 1, size=200)
    z = rng.normal(0, 1, size=200)
    y = x + z  # relação multivariável
    dados = {"x": x, "z": z}
    res = pesquisa_genetica(dados, y, ["x", "z"], pop_size=30, geracoes=10, semilla=42)
    assert res["melhor_correlacao"] > 0.3 or res["melhor_correlacao"] < -0.3


def test_pesquisa_genetica_dados_reais():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2022)
    precos = np.array([c.fechamento for c in candles], dtype=float)
    retornos = np.diff(np.log(precos))

    # Features simples
    x = retornos[:-1]
    y = retornos[1:]  # prever próximo retorno

    dados = {"ret": x}
    res = pesquisa_genetica(dados, y, ["ret"], pop_size=20, geracoes=5, semilla=42)
    assert "melhor_expressao" in res
    assert "melhor_correlacao" in res
    assert len(res["historico"]) == 5
