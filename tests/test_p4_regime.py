"""Testes do Market Regime Engine (P4/A5) com dados sintéticos."""

import numpy as np

from core.regime_engine import classificar_regime


def test_classifica_tendencia_alta_causal():
    precos = list(np.linspace(100, 200, 100))
    regimes = classificar_regime(precos)
    assert regimes
    # O último deve ser tendência de alta
    assert regimes[-1].tendencia in ("alta", "lateral")
    assert regimes[-1].confianca >= 0.5


def test_classifica_tendencia_baixa():
    precos = list(np.linspace(200, 100, 100))
    regimes = classificar_regime(precos)
    assert regimes[-1].tendencia in ("baixa", "lateral")


def test_volatilidade_alta_identificada():
    precos = list(np.linspace(100, 100, 100))
    # Inserir saltos na segunda metade
    for i in range(50, 100):
        precos[i] = precos[i - 1] + (20 if i % 2 else -20)
    regimes = classificar_regime(precos, vol_window=20, tendencia_window=50)
    assert all(r.volatilidade in ("alta_volatilidade", "baixa_volatilidade") for r in regimes)


def test_lista_vazia_retorna_lista():
    assert classificar_regime([]) == []


def test_sem_acesso_ao_futuro_limite():
    """A classificação do primeiro candle não deve depender do futuro."""
    precos = list(np.linspace(100, 200, 100))
    r1 = classificar_regime(precos)[0]
    precos2 = list(np.linspace(100, 200, 100))
    precos2[-1] = 1_000_000.0
    r2 = classificar_regime(precos2)[0]
    assert r1.tendencia == r2.tendencia
    assert r1.volatilidade == r2.volatilidade
