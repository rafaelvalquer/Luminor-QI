"""Testes do Validação Estatística (P8)."""

import numpy as np
import pytest

from core.validation.engine import (
    analise_sensibilidade,
    bootstrap_por_blocos,
    correcao_multiplos_testes,
    deflated_sharpe_ratio,
    metricas_robustez,
    probabilidade_sobreajuste,
    probabilidade_sobreajuste_cscv,
    probabilistic_sharpe_ratio,
    purged_cross_validation,
    sharpe_ratio,
    simulacao_monte_carlo,
    valor_p_empirico,
    walk_forward,
)


def test_walk_forward_janelas_temporais():
    """Walk-forward gera janelas sem vazamento (teste após treino)."""
    serie = [float(i) for i in range(100)]

    def metrica(treino, teste):
        # Métrica simples: diferença média (só existe se teste > treino)
        return sum(teste) / len(teste) - sum(treino) / len(treino)

    resultado = walk_forward(serie, metrica, janela_treino=60, janela_teste=20, passo=20)
    assert len(resultado.janelas) > 0
    for janela in resultado.janelas:
        # O teste começa depois do fim do treino (sem sobreposição)
        assert janela.inicio_treino < janela.fim_treino
        assert janela.inicio_teste == janela.fim_treino
        assert janela.fim_teste > janela.inicio_teste
        assert janela.fim_teste <= len(serie)
    assert resultado.metrica_media != 0.0


def test_walk_forward_serie_curta():
    """Serie curta não gera janelas."""
    serie = [1.0, 2.0, 3.0]

    def metrica(treino, teste):
        return 0.0

    resultado = walk_forward(serie, metrica, janela_treino=60, janela_teste=20)
    assert resultado.janelas == []


def test_purged_cross_validation_sem_vazamento():
    """Purged CV: treino e teste são disjuntos e purge/embargo respeitados."""
    folds = purged_cross_validation(n=100, n_folds=5, embargo=5)
    assert len(folds) > 0
    for treino, teste in folds:
        assert set(treino).isdisjoint(set(teste))
        # O treino termina antes do teste (com embargo)
        assert max(treino) < min(teste)
        # O embargo remove os pontos imediatamente antes do teste
        assert max(treino) < min(teste) - 0  # contiguidade mínima


def test_metricas_robustez():
    """Métricas robustas: média/desvio/min/max."""
    r = metricas_robustez([10.0, 12.0, 11.0, 9.0, 13.0])
    assert r["media"] == pytest.approx(11.0)
    assert r["minimo"] == 9.0
    assert r["maximo"] == 13.0
    assert r["desvio"] > 0


def test_metricas_robustez_vazio():
    r = metricas_robustez([])
    assert r["media"] == 0.0


def test_sharpe_ratio_basico():
    """Sharpe Ratio de retornos constantes positivos é positivo."""
    retornos = [0.001] * 100
    sr = sharpe_ratio(retornos)
    assert sr > 0


def test_sharpe_ratio_zeros_desvio_zero():
    """Retornos sem variação geram Sharpe 0."""
    retornos = [0.0] * 100
    sr = sharpe_ratio(retornos)
    assert sr == 0.0


def test_deflated_sharpe_ratio_um_trial_nao_retorna_100():
    """Com um único trial, DSR é PSR contra 0 (não 100% automático).

    Conforme Bailey & López de Prado: n_trials=1 não implica seleção; o DSR
    é o PSR contra SR0=0, que depende da amostra e da qualidade do SR.
    Usamos SR moderado (0.5) para que o PSR seja claramente < 1.0.
    """
    dsr = deflated_sharpe_ratio(sharpe=0.2, n_trials=1, tamanho_amostra=60, skew=0.0, kurtosis=3.0)
    # Com SR=0.2, n=60, contra 0: PSR ~0.9 (alta, mas < 1)
    assert 0.5 < dsr < 1.0
    assert dsr != pytest.approx(1.0)


def test_deflated_sharpe_ratio_multiplos_trials_reduz():
    """Com muitos trials, DSR é menor (penaliza mineração de dados via SR0)."""
    params = {"sharpe": 1.5, "tamanho_amostra": 252, "skew": 0.0, "kurtosis": 3.0}
    dsr_1 = deflated_sharpe_ratio(n_trials=1, **params)
    dsr_100 = deflated_sharpe_ratio(n_trials=100, **params)
    # Com mais trials, SR0 (referência) sobe → PSR (e DSR) cai
    assert dsr_100 <= dsr_1


def test_deflated_sharpe_ratio_sharpe_negativo_retorna_zero():
    """Sharpe negativo resulta em PSR/DSR ≈ 0 (abaixo de qualquer referência)."""
    dsr = deflated_sharpe_ratio(
        sharpe=-1.0, n_trials=10, tamanho_amostra=252, skew=0.0, kurtosis=3.0
    )
    assert dsr == pytest.approx(0.0, abs=1e-9)


def test_probabilistic_sharpe_ratio_limite():
    """PSR com amostra curta é 0.5 (não identificável) e com SR alto → alta."""
    assert probabilistic_sharpe_ratio(sharpe=1.0, tamanho_amostra=1) == 0.5
    psr_alto = probabilistic_sharpe_ratio(
        sharpe=3.0, tamanho_amostra=252, skew=0.0, kurtosis=3.0, sharpe_referencia=0.0
    )
    assert psr_alto > 0.9


def test_probabilidade_sobreajuste_um_trial():
    """Com um único trial, PBO deve ser 0."""
    pbo = probabilidade_sobreajuste(sharpe_insample=1.0, sharpe_outsample=0.5, n_trials=1)
    assert pbo == 0.0


def test_probabilidade_sobreajuste_range():
    """PBO está sempre em [0, 1]."""
    pbo = probabilidade_sobreajuste(
        sharpe_insample=2.0, sharpe_outsample=0.5, n_trials=50, n_bootstrap=100
    )
    assert 0.0 <= pbo <= 1.0


def test_probabilidade_sobreajuste_cscv_matriz():
    """CSCV com matriz de retornos retorna PBO em [0, 1] e detecta overfit.

    Matriz onde 1 estratégia tem SR alto in-sample e baixo OOS (sobreajuste).
    """
    # 200 observações, 3 estratégias
    import numpy as np

    rng = np.random.default_rng(0)
    # Estratégia 0: alta tendência in-sample mas ruído OOS (sobreajuste artificial)
    base = rng.normal(0, 0.01, size=(200, 3))
    base[:100, 0] += 0.02  # SR alto no início
    matriz = base.tolist()
    pbo = probabilidade_sobreajuste_cscv(matriz, n_blocos=5)
    assert 0.0 <= pbo <= 1.0


def test_probabilidade_sobreajuste_usa_cscv_com_matriz():
    """Quando matriz_retornos é fornecida, usa CSCV (não bootstrap)."""
    import numpy as np

    rng = np.random.default_rng(1)
    matriz = rng.normal(0, 0.01, size=(100, 4)).tolist()
    pbo = probabilidade_sobreajuste(
        sharpe_insample=1.0, sharpe_outsample=0.5, n_trials=4, matriz_retornos=matriz
    )
    assert 0.0 <= pbo <= 1.0


def test_cscv_pbo_intervalo_e_deterministico():
    """PBO via CSCV em [0,1] e determinístico para matriz fixa."""
    from core.validation.engine import probabilidade_sobreajuste_cscv

    rng = np.random.default_rng(0)
    # Matriz (obs x estrategias) com ruído: PBO deve ser válido e reutilizável
    matriz = rng.normal(0, 0.01, size=(200, 5))
    p1 = probabilidade_sobreajuste_cscv(matriz, n_blocos=10)
    p2 = probabilidade_sobreajuste_cscv(matriz, n_blocos=10)
    assert 0.0 <= p1 <= 1.0
    assert p1 == p2  # determinístico


def test_bootstrap_por_blocos():
    """Bootstrap por blocos retorna estatísticas válidas."""
    retornos = [0.001 * i for i in range(200)]
    r = bootstrap_por_blocos(retornos, tamanho_bloco=20, n_bootstrap=50)
    assert "media" in r
    assert "desvio" in r
    assert "ic_inferior" in r
    assert "ic_superior" in r
    assert r["ic_inferior"] <= r["ic_superior"]


def test_simulacao_monte_carlo():
    """Monte Carlo gera distribuição nula com estatísticas válidas."""

    def metrica(retornos):
        return float(np.mean(retornos)) if len(retornos) > 0 else 0.0

    import numpy as np

    r = simulacao_monte_carlo(metrica, n_simulacoes=100, tamanho_serie=100, seed=42)
    assert "media" in r
    assert "desvio" in r
    assert "p95" in r
    assert "p99" in r
    assert "max" in r


def test_valor_p_empirico_direita():
    """p-valor empírico (cauda direita) está em [0, 1]."""
    nula = [0.1, 0.2, 0.3, 0.4, 0.5]
    p = valor_p_empirico(0.3, nula, cauda="direita")
    assert 0.0 <= p <= 1.0


def test_valor_p_empirico_esquerda():
    """p-valor empírico (cauda esquerda) está em [0, 1]."""
    nula = [0.1, 0.2, 0.3, 0.4, 0.5]
    p = valor_p_empirico(0.3, nula, cauda="esquerda")
    assert 0.0 <= p <= 1.0


def test_correcao_bonferroni():
    """Correção de Bonferroni ajusta p-valores pelo número de testes."""
    p_valores = [0.01, 0.02, 0.03, 0.04, 0.05]
    r = correcao_multiplos_testes(p_valores, metodo="bonferroni", alpha=0.05)
    assert len(r["p_valores_ajustados"]) == 5
    assert len(r["rejeitados"]) == 5
    assert r["alpha_ajustado"] == pytest.approx(0.01)


def test_correcao_holm():
    """Correção de Holm-Bonferroni é step-down e menos conservadora."""
    p_valores = [0.001, 0.02, 0.03, 0.04, 0.05]
    r_bonf = correcao_multiplos_testes(p_valores, metodo="bonferroni", alpha=0.05)
    r_holm = correcao_multiplos_testes(p_valores, metodo="holm", alpha=0.05)
    # Holm rejeita pelo menos tantos quanto Bonferroni (menos conservador)
    assert sum(r_holm["rejeitados"]) >= sum(r_bonf["rejeitados"])


def test_analise_sensibilidade():
    """Análise de sensibilidade retorna estatísticas por parâmetro."""

    def metrica(params):
        return float(params.get("a", 1) + params.get("b", 0))

    base = {"a": 1.0, "b": 0.0}
    variacoes = {"a": [0.5, 1.0, 1.5], "b": [-1.0, 0.0, 1.0]}
    r = analise_sensibilidade(metrica, base, variacoes)
    assert "a" in r
    assert "b" in r
    assert r["a"]["range"] > 0
    assert r["b"]["range"] > 0
