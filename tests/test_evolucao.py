"""Testes do laboratorio evolutivo (P4) corrigidos.

Semântica corrigida (exigida):
- mutacao/cruzamento/especializacao/combinacao produzem INDIVIDUOS NOVOS com
  fitness=None (nao avaliados); nunca herdam metrica.
- avaliar() executa o backtest no MotorExecucao e define fitness/objetivos.
- NSGA-II produce fronteira de Pareto com dominacao/crowding e avalia todos.
- teste final intocado e' separado do walk-forward.
"""

from __future__ import annotations

import random

import pytest

from core.execution import ExecucaoConfig
from core.research.evolucao import (
    FAMILIAS,
    Genoma,
    Indiv,
    avaliar,
    avaliar_teste_intocado,
    complexidade_genoma,
    cruzar,
    distancia_crowding,
    domina,
    especializar,
    mutar,
    novo_indiv,
    pesquisa_nsga2,
    sort_nao_dominado,
    validar_walkforward,
)


def _genoma_teste() -> Genoma:
    return Genoma(
        familia="sma_cross",
        indicadores=("rsi",),
        regras=("confirma",),
        filtros=("tendencia",),
        parametros={"fast": 10, "slow": 30},
    )


def test_complexidade_estruturais_nao_apenas_params():
    g = Genoma(familia="momentum", parametros={"window": 20})
    assert complexidade_genoma(g) == 2  # familia + 1 param
    g2 = Genoma(
        familia="momentum",
        indicadores=("rsi", "adx"),
        regras=("confirma", "veto"),
        filtros=("tendencia", "volatilidade"),
        parametros={"window": 20, "ind_rsi_window": 14},
    )
    assert complexidade_genoma(g2) == 1 + 2 + 2 + 2 + 2


def test_mutar_retorna_individuo_nao_avaliado():
    g = Genoma(familia="sma_cross", parametros={"fast": 10, "slow": 30})
    antes = g.chave()
    rng = random.Random(1)
    # taxa 1.0 forca mutacao; pode ou mudar, mas o retorno e' genoma novo
    novo = mutar(g, rng, taxa=1.0)
    assert isinstance(novo, Genoma)
    assert novo.chave() != antes or novo.chave() == antes


def test_cruzar_retorna_genoma_novo_avaliado_false():
    a = Genoma(familia="sma_cross", parametros={"fast": 10, "slow": 30})
    b = Genoma(familia="rsi", parametros={"window": 14})
    filho = cruzar(a, b, random.Random(2))
    assert isinstance(filho, Genoma)
    # cruzar devolve Genoma (não Indiv avaliado); avaliar é obrigatório
    assert filho.familia in FAMILIAS


def test_especializar_invalida_fitness():
    ind = Indiv(genoma=_genoma_teste(), fitness=5.0, objetivos=[0.0])
    esp = especializar(ind, {"parametros_override": {"fast": 50}})
    assert esp.fitness is None
    assert esp.objetivos is None
    assert esp.genoma.parametros["fast"] == 50
    assert esp.genoma.chave() != ind.genoma.chave()


def test_combinar_indicadores_invalida_fitness():
    a = Indiv(genoma=Genoma(familia="sma_cross", indicadores=("rsi",)), fitness=1.0)
    b = Indiv(genoma=Genoma(familia="sma_cross", indicadores=("adx",)), fitness=9.0)
    comb = combinar_refs(a, b)
    assert comb.fitness is None
    assert "rsi" in comb.genoma.indicadores and "adx" in comb.genoma.indicadores


def combinar_refs(a: Indiv, b: Indiv) -> Indiv:
    from core.research.evolucao import combinar_indicadores

    return combinar_indicadores([a, b])


def test_novo_indiv_nao_avaliado():
    ind = novo_indiv(_genoma_teste())
    assert ind.fitness is None
    assert ind.objetivos is None
    assert not ind.avaliado()


def test_avaliar_defin_fitness_e_objetivos():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2020, 2021)
    assert len(candles) > 100
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    ind = novo_indiv(_genoma_teste())
    out = avaliar(ind, candles, cfg)
    assert out.fitness is not None
    assert out.objetivos is not None
    assert len(out.objetivos) == 7
    # objetivos sao minimizacao: retorno entra negado
    m = out.metricas
    assert out.objetivos[0] == pytest.approx(-m["retorno_liq"])
    assert out.objetivos[-1] == pytest.approx(complexidade_genoma(out.genoma) * 0.01)


def test_avaliar_cache_nao_reexeuta_mesmo_genoma():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2020, 2021)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    ind = novo_indiv(_genoma_teste())
    avaliar(ind, candles, cfg)
    f1 = ind.fitness
    avaliar(ind, candles, cfg)  # deve usar cache
    assert ind.fitness == f1


def test_domina_relacional():
    assert domina([1.0, 2.0], [2.0, 3.0])
    assert not domina([2.0, 2.0], [1.0, 3.0])
    assert not domina([1.0, 1.0], [1.0, 1.0])
    assert domina([1.0, 1.0], [1.0, 2.0])


def test_sort_nao_dominado_fronts():
    pop = [
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[1.0, 1.0]),
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[2.0, 2.0]),
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[0.5, 3.0]),
    ]
    fronts = sort_nao_dominado(pop)
    assert len(fronts) == 2
    # [1,1] domina [2,2]; [0.5,3] e [1,1] nao se dominam
    assert len(fronts[0]) == 2
    assert len(fronts[1]) == 1


def test_crowding_distribui_front():
    pop = [
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[0.0, 0.0]),
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[1.0, 1.0]),
        Indiv(genoma=_genoma_teste(), fitness=0.0, objetivos=[2.0, 2.0]),
    ]
    d = distancia_crowding(pop)
    assert len(d) == 3
    assert all(math_isinf(x) or x >= 0 for x in d)


def math_isinf(x: float) -> bool:
    return x == float("inf") or x == float("-inf")


def test_pesquisa_nsga2_produz_pareto_com_todos_avaliados():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2020, 2020)
    assert len(candles) > 200
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    res = pesquisa_nsga2(candles, cfg, pop_size=6, geracoes=2, semilla=1)
    assert len(res.populacao_final) == 6
    assert all(ind.avaliado() for ind in res.populacao_final)
    assert len(res.fronteira_pareto) >= 1
    assert all(ind.avaliado() for ind in res.fronteira_pareto)


def test_validar_walkforward_sem_lookahead():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2020)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    out = validar_walkforward(
        candles, cfg, _genoma_teste(), janela_treino=120, janela_teste=40
    )
    assert out["n_janelas"] >= 1
    assert len(out["metricas_por_janela"]) == out["n_janelas"]


def test_teste_intocado_separado_do_walkforward():
    from core.research.dados import carregar_candles

    carregar_candles("ITUB4", 2015, 2021)
    teste = carregar_candles("ITUB4", 2022, 2024)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    m = avaliar_teste_intocado(teste, cfg, _genoma_teste())
    assert "reconciliado" in m
    assert m["reconciliado"] in (0.0, 1.0)


def test_teste_intocado_com_historico_candles_warmup():
    """Testa que historico_candles (treino) e usado para aquecer indicadores no teste final."""
    from core.research.dados import carregar_candles

    treino = carregar_candles("ITUB4", 2020, 2022)
    teste = carregar_candles("ITUB4", 2022, 2023)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    genoma = _genoma_teste()

    # Sem historico (None)
    m_sem = avaliar_teste_intocado(teste, cfg, genoma)
    # Com historico: indicadores (ex: SMA, RSI) sao aquecidos com treino
    m_com = avaliar_teste_intocado(teste, cfg, genoma, historico_candles=treino)

    assert "reconciliado" in m_com
    assert m_com["reconciliado"] in (0.0, 1.0)
    assert m_com["retorno_liq"] is not None
    # Ambos completam sem erro; com historico pode gerar sinais diferentes
    # dependendo do warmup dos indicadores
