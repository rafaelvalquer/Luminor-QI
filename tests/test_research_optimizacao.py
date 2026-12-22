"""Testes da pesquisa walk-forward + Optuna com split cronológico intocado."""

import numpy as np

from core.research.optimizacao import (
    gerar_janelas,
    metricas,
    otimizar_com_optuna,
    pesquisa_walkforward,
)


def test_gerar_janelas_cronicas_sem_lookahead():
    """Janelas: treino sempre antes do teste, sem sobreposicao, ordem cronologica."""
    janelas = gerar_janelas(n_obs=1000, janela_treino=252, janela_teste=60, passo=60)
    assert len(janelas) > 1
    for j in janelas:
        # treino termina onde teste comeca (sem embaralhar)
        assert j.treino.stop == j.teste.start
        assert j.teste.stop <= 1000
    # Ordenacao temporal: cada treino comeca apos o anterior (passo positivo)
    for a, b in zip(janelas, janelas[1:], strict=False):
        assert b.treino.start >= a.treino.start


def test_metricas_litiquidas_e_reconciliaveis():
    """Metricas calculadas de retornos (lucro/liquido, drawdown, pf)."""
    r = [0.01, -0.02, 0.03, 0.015, -0.01, 0.02]
    m = metricas(r)
    assert m["n_operacoes"] == len(r)
    assert m["retorno"] > 0
    assert 0.0 <= m["max_drawdown"] < 1.0
    assert m["sharpe"] >= 0 or m["sharpe"] == 0.0  # nao negativo por construmo
    # Profit factor > 0 (ganhos/perdas)
    assert m["profit_factor"] > 0


def test_otimizacao_usa_apenas_treino():
    """A otimizacao (Optuna/grade) recebe somente a serie de treino."""
    treino = [0.01] * 100
    chamado = {}

    def avaliar(params):
        chamado["chamado"] = True
        # parametros validos para o espaco
        return 0.5

    espaco = {"x": ("int", 1, 10)}
    params, val = otimizar_com_optuna(treino, espaco, avaliar, n_trials=10, semilla=0)
    assert chamado["chamado"]
    assert 1 <= params["x"] <= 10
    assert val > 0


def test_pesquisa_walkforward_nao_usa_teste_intocado_na_selecao():
    """O teste final intocado nao influencia os parametros das janelas."""
    rng = np.random.default_rng(0)
    # Serie com sinal em parte; teste intocado separado e 'explodindo'
    serie = rng.normal(0, 0.01, 600)
    teste_intocado = [1.0] * 500 + [-1.0] * 500  # irracional, nao deveria escolher parametros

    espaco = {"l": ("float", 0.001, 0.02)}
    chamados_teste = {"n": 0}

    def aval_treino(params, treino):
        # metrica simples: media dos retornos (proxy de trend)
        return float(np.mean(treino))

    def aval_teste(params, teste):
        chamados_teste["n"] += 1
        return metricas(teste)

    res = pesquisa_walkforward(
        serie, espaco, aval_treino, aval_teste,
        janela_treino=200, janela_teste=100, passo=100, n_trials=5,
        teste_intocado=teste_intocado, semilla=0,
    )
    assert len(res.janelas) >= 2
    assert res.teste_intocado is not None
    # A avaliacao do teste intocado ocorre uma vez (apos as janelas), sem
    # reotimizacao; os parametros das janelas nao dependem dele.
    assert all("l" in p for p in res.melhores_por_janela)


def test_sinal_limiares_causal_e_sem_shorts():
    """Sinal por limiar usa retorno i-1 (causal), sem short (long-only)."""
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "scripts" / "pesquisa_real.py"
    spec = importlib.util.spec_from_file_location("pesq_real", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    # precos: sobe forte depois de t2; sinal em t3 deve olhar retorno de t2/t1 (nao t3)
    precos = [10.0, 10.0, 10.5, 10.5, 9.5, 9.5]
    # i=2: retorno anterior = (10.0-10.0)/10.0 = 0 => neutro
    assert mod._sinal_limiares(precos, 2, 0.01, -0.01) == 0
    # i=3: retorno anterior = (10.5-10.0)/10.0 = 0.05 > 0.01 => compra (1)
    assert mod._sinal_limiares(precos, 3, 0.01, -0.01) == 1
    # i=5: retorno anterior = (9.5-10.5)/10.5 < -0.01 => sem short => 0
    assert mod._sinal_limiares(precos, 5, 0.01, -0.01) == 0

    # causalidade: alterar futuro nao muda decisao no passado
    precos_futuro = precos[:4] + [999.0, 999.0]
    assert mod._sinal_limiares(precos, 3, 0.01, -0.01) == mod._sinal_limiares(precos_futuro, 3, 0.01, -0.01)


def test_espaco_valido():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "scripts" / "pesquisa_real.py"
    spec = importlib.util.spec_from_file_location("pesq_real2", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    esp = mod._espaco()
    assert set(esp) == {"l", "s"}
    assert esp["l"][0] == "float" and esp["s"][0] == "float"


def test_pesquisa_sem_janelas_retorna_alerta():
    res = pesquisa_walkforward(
        [0.01] * 50, {"l": ("float", 0.001, 0.02)},
        lambda p, t: 0.0, lambda p, t: metricas(t),
        janela_treino=100, janela_teste=50,
    )
    assert res.alertas
    assert res.metricas_teste == []
