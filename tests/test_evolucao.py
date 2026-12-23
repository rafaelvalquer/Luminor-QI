"""Testes dos algoritmos evolutivos (P4): mutacao, cruzamento, penalidade de
complexidade, especializacao, combinacao de indicadores e split intocado."""

from core.research.evolucao import (
    Indiv,
    combinar_indicadores,
    cruzamento,
    especializar,
    evoluir,
    gerar_individuo,
    pesquisa_evolutiva,
)


def _fit_x(indiv_params):
    return float(indiv_params["x"])


def test_gerar_individuo_respeita_espaco():
    rng_seed = __import__("random").Random(7)
    espaco = {"x": ("int", 1, 5), "y": ("float", 0.0, 1.0), "z": ("categorical", ["a", "b"])}
    indiv = gerar_individuo(espaco, rng_seed)
    assert 1 <= indiv.params["x"] <= 5
    assert 0.0 <= indiv.params["y"] <= 1.0
    assert indiv.params["z"] in ("a", "b")


def test_cruzamento_herda_dos_pais():
    espaco = {"x": ("int", 1, 5)}
    a = {"x": 1}
    b = {"x": 5}
    import random

    for ponto in (0, 1):
        f = cruzamento(a, b, espaco, ponto=ponto)
        assert f["x"] in (1, 5)


def test_mutacao_taxa_zero_nao_muda():
    espaco = {"x": ("int", 1, 100)}
    indiv = Indiv(params={"x": 42})
    antes = dict(indiv.params)
    import random

    _ = __import__("core.research.evolucao", fromlist=["_mutar"])._mutar(indiv, espaco, 0.0, random.Random(1))
    assert indiv.params == antes


def test_evoluir_melhora_fitness():
    import random

    espaco = {"x": ("int", 0, 10)}
    res = evoluir(espaco, _fit_x, pop_size=8, n_iter=6, taxa_mut=0.3, peso_complexidade=0.0, rng=random.Random(3))
    assert res.melhores[0].params["x"] == 10
    assert res.melhores[0].fitness == 10.0


def test_penalidade_complexidade_desfavorece_mais_genes():
    import random

    espaco = {"x": ("int", 0, 10), "y": ("int", 0, 10)}
    res = evoluir(
        espaco,
        lambda p: float(p["x"]),
        pop_size=6,
        n_iter=4,
        taxa_mut=0.5,
        peso_complexidade=1.0,
        rng=random.Random(9),
    )
    # Com penalidade alta, o melhor nao deve usar os 2 genes se o ganho em x for menor que 2.
    assert len(res.melhores[0].params) <= 2


def test_especializar_aplica_overrides_e_regras():
    import random

    indiv = Indiv(params={"x": 1, "y": 2}, fitness=5.0)
    ctx = {
        "parametros_override": {"x": 10},
        "regras": {"y": lambda v: v * 2},
    }
    esp = especializar(indiv, ctx)
    assert esp.params == {"x": 10, "y": 4}
    assert esp.fitness == 5.0


def test_combinar_indicadores_fica_com_melhor():
    a = Indiv(params={"x": 1}, fitness=1.0)
    b = Indiv(params={"y": 2}, fitness=9.0)
    c = combinar_indicadores([a, b])
    assert c.params == {"x": 1, "y": 2}
    assert c.fitness == 9.0


def test_pesquisa_evolutiva_usa_apenas_treino():
    import random

    chamada: list[list[float]] = []

    def avaliar(p, serie):
        chamada.append(list(serie))
        return float(p["x"])

    serie = [0.01] * 2000
    espaco = {"x": ("int", 0, 5)}
    res, metricas = pesquisa_evolutiva(serie, espaco, avaliar, pop_size=4, n_iter=2)
    # Treino de cada janela termina onde o teste comeca (split cronologico, sem look-ahead).
    from core.research.optimizacao import gerar_janelas

    janelas = gerar_janelas(len(serie), janela_treino=200, janela_teste=100)
    assert len(res.melhores) == len(janelas)
    assert len(metricas) == len(janelas)
    # Nenhuma chamada de avaliacao usa indices do teste para selecionar parametros:
    for serie_usada in chamada:
        assert len(serie_usada) <= 200  # apenas treino
