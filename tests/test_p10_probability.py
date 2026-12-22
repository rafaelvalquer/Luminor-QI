"""Testes do Probability Engine (P10)."""

import pytest

from core.probability_engine import (
    RegressaoLogistica,
    brier_score,
    calibracao_probabilistica,
    classificar_direcao,
    estatisticas_retorno,
    log_loss,
    probabilidade_alvo_stop,
    probabilidade_valorizacao,
    validacao_fora_amostra,
)


def test_probabilidade_valorizacao_retornos_positivos():
    """Probabilidade de valorização com retornos majoritariamente positivos."""
    retornos = [0.01, 0.02, -0.01, 0.03, 0.005]
    p = probabilidade_valorizacao(retornos, ativo="ITUB4", data_referencia="2024-01-15")
    assert 0.0 <= p.prob_valorizacao <= 1.0
    assert 0.0 <= p.prob_desvalorizacao <= 1.0
    assert p.prob_valorizacao + p.prob_desvalorizacao + p.prob_estavel == pytest.approx(1.0)
    assert p.prob_valorizacao > 0.5  # 4 de 5 são positivos


def test_probabilidade_valorizacao_vazio():
    """Lista vazia retorna probabilidades zero."""
    p = probabilidade_valorizacao([], ativo="X")
    assert p.prob_valorizacao == 0.0
    assert p.prob_desvalorizacao == 0.0
    assert p.prob_estavel == 0.0


def test_estatisticas_retorno():
    """Estatísticas descritivas de retornos."""
    retornos = [0.01, 0.02, -0.01, 0.03, 0.005, -0.02, 0.015]
    e = estatisticas_retorno(retornos)
    assert e.media == pytest.approx(sum(retornos) / len(retornos))
    assert e.mediana == pytest.approx(sorted(retornos)[len(retornos) // 2])
    assert e.desvio >= 0
    assert e.minimo <= e.mediana <= e.maximo
    assert e.quantil_5 <= e.quantil_25 <= e.quantil_75 <= e.quantil_95


def test_estatisticas_retorno_vazio():
    """Lista vazia retorna estatísticas zeradas."""
    e = estatisticas_retorno([])
    assert e.media == 0.0
    assert e.desvio == 0.0


def test_probabilidade_alvo_stop():
    """Probabilidade de atingir alvo e stop via Monte Carlo."""
    retornos = [0.001] * 100  # tendência de alta consistente
    pa = probabilidade_alvo_stop(
        retornos=retornos,
        ativo="PETR4",
        horizonte_dias=10,
        preco_atual=100.0,
        alvo=105.0,
        stop=95.0,
        n_simulacoes=200,
        seed=42,
    )
    assert 0.0 <= pa.prob_atingir_alvo <= 1.0
    assert 0.0 <= pa.prob_atingir_stop <= 1.0
    assert 0.0 <= pa.prob_ninghum <= 1.0
    assert pa.n_simulacoes == 200


def test_probabilidade_alvo_stop_sem_alvo_ou_stop():
    """Sem alvo nem stop, probabilidades são zero."""
    pa = probabilidade_alvo_stop(
        retornos=[0.01] * 10,
        ativo="X",
        horizonte_dias=5,
        preco_atual=100.0,
        alvo=None,
        stop=None,
        n_simulacoes=50,
    )
    assert pa.prob_atingir_alvo == 0.0
    assert pa.prob_atingir_stop == 0.0


def test_regressao_logistica_treino_e_previsao():
    """Regressão logística treina e prevê probabilidade."""
    amostras = [
        {"sma": 1.0, "rsi": 30.0},
        {"sma": 1.1, "rsi": 35.0},
        {"sma": 0.9, "rsi": 70.0},
        {"sma": 0.85, "rsi": 75.0},
        {"sma": 1.05, "rsi": 40.0},
        {"sma": 0.95, "rsi": 65.0},
    ]
    y = [1, 1, 0, 0, 1, 0]  # alta quando sma/rsi baixos
    modelo = RegressaoLogistica(taxa_aprendizagem=0.1, n_iteracoes=2000, seed=42)
    modelo.treinar(amostras, y, nomes_features=["sma", "rsi"])
    assert modelo._treinado
    prob = modelo.prever_probabilidade({"sma": 1.1, "rsi": 30.0})
    assert 0.0 <= prob <= 1.0
    classe = modelo.prever_classe({"sma": 1.1, "rsi": 30.0})
    assert classe in (0, 1)


def test_classificar_direcao():
    """Classificação de direção para múltiplas amostras de teste."""
    amostras_treino = [
        {"sma": 1.0, "rsi": 30.0},
        {"sma": 1.1, "rsi": 35.0},
        {"sma": 0.9, "rsi": 70.0},
        {"sma": 0.85, "rsi": 75.0},
    ]
    y_treino = [1, 1, 0, 0]
    amostras_teste = [
        {"sma": 1.05, "rsi": 32.0},
        {"sma": 0.9, "rsi": 68.0},
    ]
    resultados = classificar_direcao(
        amostras_treino, y_treino, amostras_teste, nomes_features=["sma", "rsi"]
    )
    assert len(resultados) == 2
    for r in resultados:
        assert 0.0 <= r.prob_classe_1 <= 1.0
        assert r.classe_predita in (0, 1)
        assert "sma" in r.features
        assert "rsi" in r.features


def test_brier_score():
    """Brier Score entre 0 e 1; previsão perfeita dá 0."""
    probs = [0.1, 0.9, 0.8, 0.2]
    outs = [0, 1, 1, 0]
    bs = brier_score(probs, outs)
    assert 0.0 <= bs <= 1.0
    # Previsão perfeita
    bs_perfeito = brier_score([1.0, 0.0], [1, 0])
    assert bs_perfeito == 0.0


def test_log_loss():
    """Log Loss menor para previsões confiantes e corretas."""
    probs = [0.9, 0.1]
    outs = [1, 0]
    ll = log_loss(probs, outs)
    assert ll >= 0.0
    # Previsão perfeita (com epsilon) dá log_loss próximo de 0
    ll_perfeito = log_loss([1.0 - 1e-15, 1e-15], [1, 0])
    assert ll_perfeito < ll


def test_calibracao_probabilistica():
    """Calibração retorna métricas válidas."""
    probs = [0.1, 0.2, 0.3, 0.7, 0.8, 0.9]
    outs = [0, 0, 0, 1, 1, 1]
    cal = calibracao_probabilistica(probs, outs, n_bins=3)
    assert cal.n_observacoes == 6
    assert 0.0 <= cal.brier_score <= 1.0
    assert cal.log_loss >= 0.0
    assert cal.incerteza >= 0.0


def test_validacao_fora_amostra():
    """Validação fora da amostra retorna métricas de classificação."""
    amostras_treino = [
        {"sma": 1.0, "rsi": 30.0},
        {"sma": 1.1, "rsi": 35.0},
        {"sma": 0.9, "rsi": 70.0},
        {"sma": 0.85, "rsi": 75.0},
        {"sma": 1.05, "rsi": 32.0},
        {"sma": 0.88, "rsi": 68.0},
    ]
    y_treino = [1, 1, 0, 0, 1, 0]
    amostras_teste = [
        {"sma": 1.08, "rsi": 33.0},
        {"sma": 0.92, "rsi": 69.0},
        {"sma": 1.02, "rsi": 31.0},
    ]
    y_teste = [1, 0, 1]
    resultado = validacao_fora_amostra(
        amostras_treino, y_treino, amostras_teste, y_teste, nomes_features=["sma", "rsi"]
    )
    assert resultado.n_treino == 6
    assert resultado.n_teste == 3
    assert 0.0 <= resultado.acuracia <= 1.0
    assert 0.0 <= resultado.precisao <= 1.0
    assert 0.0 <= resultado.recall <= 1.0
    assert 0.0 <= resultado.f1_score <= 1.0
    assert resultado.auc_roc is None or 0.0 <= resultado.auc_roc <= 1.0


def test_validacao_fora_amostra_teste_vazio():
    """Teste vazio retorna métricas zeradas."""
    resultado = validacao_fora_amostra([], [], [], [])
    assert resultado.n_treino == 0
    assert resultado.n_teste == 0
    assert resultado.acuracia == 0.0
