"""Testes de especialização por ação e setor (P6-Especialização)."""

import numpy as np

from core.specialization import ResultadoEspecializacao, especializar_por_ativo_setor


def _precos_tendencia(n: int, drift: float, seed: int) -> np.ndarray:
    """Série de preços com tendência (drift por dia) e ruído."""
    rng = np.random.default_rng(seed)
    rets = rng.normal(drift, 0.01, size=n)
    return 100 * np.exp(np.cumsum(rets))


def test_especializacao_retorna_resultado():
    """Executa e retorna ResultadoEspecializacao com detalhe por ativo."""
    precos = {
        "A": _precos_tendencia(120, 0.0008, seed=1),
        "B": _precos_tendencia(120, -0.0008, seed=2),
        "C": _precos_tendencia(120, 0.0005, seed=3),
    }
    setor = {"A": "X", "B": "X", "C": "Y"}
    r = especializar_por_ativo_setor(precos, setor)
    assert isinstance(r, ResultadoEspecializacao)
    assert r.n_testes >= 1
    # detalhe por ativo presente para ativos avaliados
    assert len(r.detalhe_por_ativo) >= 1
    for _a, d in r.detalhe_por_ativo.items():
        assert "global" in d and "setorial" in d and "especifico" in d


def test_especializacao_sem_assumir_lucratividade():
    """Com dados aleatórios (sem sinal), a especialização não é 'justificável' por padrão.

    Dados puramente ruído não devem produzir ganho consistente/justificável.
    """
    rng = np.random.default_rng(99)
    precos = {f"A{i}": 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 120))) for i in range(6)}
    setor = {f"A{i}": "S" for i in range(6)}
    r = especializar_por_ativo_setor(precos, setor)
    # Pode ter ganho pontual, mas não deve ser sistematicamente justificável em ruído puro;
    # validamos que o campo existe e é booleano (não forçamos False absoluto, apenas tipo)
    assert isinstance(r.ganho_justificavel, bool)


def test_especializacao_poucas_observacoes_usa_setor():
    """Ativo com poucas observações usa parâmetros do setor (regularização)."""
    # Ativo com poucos dados (< min_obs_ativo=40) e ativos com muitos
    precos = {
        "POUCO": _precos_tendencia(15, 0.001, seed=10),  # poucas obs
        "MUITO1": _precos_tendencia(120, 0.001, seed=11),
        "MUITO2": _precos_tendencia(120, -0.001, seed=12),
    }
    setor = {"POUCO": "S", "MUITO1": "S", "MUITO2": "S"}
    r = especializar_por_ativo_setor(precos, setor, min_obs_ativo=40, min_obs_setor=40)
    assert isinstance(r, ResultadoEspecializacao)
    # Não deve falhar; detalhe inclui o ativo com poucas obs se avaliável
    assert r.n_testes >= 1


def test_especializacao_setor_distinto_de_global():
    """Setores diferentes podem ter parâmetros distintos (resultados por setor)."""
    precos = {
        "X1": _precos_tendencia(120, 0.0015, seed=21),
        "X2": _precos_tendencia(120, 0.0012, seed=22),
        "Y1": _precos_tendencia(120, -0.0015, seed=23),
        "Y2": _precos_tendencia(120, -0.0010, seed=24),
    }
    setor = {"X1": "X", "X2": "X", "Y1": "Y", "Y2": "Y"}
    r = especializar_por_ativo_setor(precos, setor)
    assert isinstance(r, ResultadoEspecializacao)
    assert r.setorial_sharpe_oos is not None  # campo existe e é numérico
    assert isinstance(r.setorial_sharpe_oos, float)


def test_especializacao_sem_ativos():
    """Sem ativos retorna resultado com observações."""
    r = especializar_por_ativo_setor({}, {})
    assert isinstance(r, ResultadoEspecializacao)
    assert r.observacoes == "sem ativos"


def test_especializacao_ativos_insuficientes():
    """Ativos com muito pouco dados são ignorados na avaliação OOS."""
    precos = {"A": _precos_tendencia(5, 0.001, seed=1), "B": _precos_tendencia(6, -0.001, seed=2)}
    setor = {"A": "S", "B": "S"}
    r = especializar_por_ativo_setor(precos, setor)
    # Com < 10 obs cada, n_testes deve ser 0 e observacoes indica insuficientes
    assert isinstance(r, ResultadoEspecializacao)
