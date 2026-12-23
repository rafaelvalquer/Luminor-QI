"""Testes do benchmark de desempenho (P2)."""

from core.research.benchmark import (
    WORKER_COUNTS,
    CacheIndicadores,
    executar_paralelamente,
    medir_indicadores,
    medir_paralelismo,
    obter_indicador,
)


def _dobro(x):
    return x * 2


def _dobla(serie):
    return [2.0 * v for v in serie]


def test_executar_paralelamente_worker1():
    """Com n_workers=1 roda sequencial e preserva indices."""
    entradas = [1, 2, 3]
    out = executar_paralelamente(_dobro, entradas, 1)
    assert out == {0: 2, 1: 4, 2: 6}


def test_executar_paralelamente_workers_multiplos():
    """Com n_workers>1 produz os mesmos resultados (indices preservados)."""
    entradas = [1, 2, 3]
    for w in (2, 4):
        out = executar_paralelamente(_dobro, entradas, w)
        assert out == {0: 2, 1: 4, 2: 6}


def test_medir_paralelismo_across_workers():
    """medir_paralelismo roda para cada worker count suportado."""
    entradas = [1, 2, 3]
    for w in WORKER_COUNTS:
        t = medir_paralelismo(_dobro, entradas, w)
        assert t >= 0.0


def test_cache_indicadores_calcula_uma_vez():
    """Cache evita recalcular o mesmo chave."""
    cache = CacheIndicadores()
    chamadas = []

    def gerar():
        chamadas.append(1)
        return [1.0, 2.0]

    v1 = cache.obter("a", gerar)
    v2 = cache.obter("a", gerar)
    assert v1 is v2
    assert len(chamadas) == 1


def test_obter_indicador_usa_cache():
    """obter_indicador calcula cada (serie_id, nome) uma unica vez."""
    chamadas = []

    def sma(serie):
        chamadas.append(1)
        return [1.0]

    indicadores = {"sma": sma}
    cache = CacheIndicadores()
    v1 = obter_indicador(indicadores, "s1", "sma", [1.0, 2.0, 3.0], cache=cache)
    v2 = obter_indicador(indicadores, "s1", "sma", [1.0, 2.0, 3.0], cache=cache)
    assert v1 is v2
    assert len(chamadas) == 1


def test_medir_indicadores_com_workers():
    """medir_indicadores roda com workers 1 e 2 e reporta tempo/entradas."""
    series = [[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]]
    indicadores = {"dobla": _dobla}
    for w in (1, 2):
        res = medir_indicadores(indicadores, series, w)
        assert res["n_entradas"] == len(series) * len(indicadores)
        assert res["n_workers"] == w
        assert res["tempo"] >= 0.0
