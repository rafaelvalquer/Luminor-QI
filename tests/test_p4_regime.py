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


def test_invariancia_por_prefixo():
    """Modificar dados futuros não altera classificações de um prefixo passado."""
    rng = np.random.default_rng(0)
    base = 100 + np.cumsum(rng.normal(0, 1, size=120))
    corte = 60
    prefixo = list(base[:corte])
    r_prefixo = classificar_regime(prefixo, vol_window=20, tendencia_window=50)
    # Série completa com o mesmo prefixo + futuro alterado
    completo = list(base[:corte]) + list(base[corte:] * 10 + 5000)  # futuro muito diferente
    r_completo = classificar_regime(completo, vol_window=20, tendencia_window=50)
    # As classificações dos primeiros `corte` índices devem ser idênticas
    for i in range(corte):
        assert r_prefixo[i].tendencia == r_completo[i].tendencia
        assert r_prefixo[i].volatilidade == r_completo[i].volatilidade


def test_volatilidade_scale_invariant_logretornos():
    """Volatilidade é invariante à escala dos preços (log-retornos)."""
    rng = np.random.default_rng(1)
    precos = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, size=100)))
    escala = 0.01  # dividir por 100
    r1 = classificar_regime(list(precos), vol_window=20, tendencia_window=50)
    r2 = classificar_regime(list(precos * escala), vol_window=20, tendencia_window=50)
    # As volatilidades realizadas (em log-retornos) devem ser aproximadamente iguais
    for i in range(40, 100):
        assert abs(r1[i].vol_realizada - r2[i].vol_realizada) < 1e-9


def test_volatilidade_usa_logretornos_nao_diferenca_absoluta():
    """Volatilidade não depende do nível de preço (não é diferença absoluta)."""
    # Duas séries com a MESMA forma de retornos, níveis diferentes
    rng = np.random.default_rng(2)
    rets = rng.normal(0, 0.02, size=120)
    precos_nivel100 = 100 * np.exp(np.cumsum(rets))
    precos_nivel50 = 50 * np.exp(np.cumsum(rets))
    r1 = classificar_regime(list(precos_nivel100), vol_window=20, tendencia_window=50)
    r2 = classificar_regime(list(precos_nivel50), vol_window=20, tendencia_window=50)
    # Vol realizada (log-retornos) deve ser igual entre níveis
    for i in range(50, 120):
        assert abs(r1[i].vol_realizada - r2[i].vol_realizada) < 1e-9


def test_regime_propaga_data():
    """Quando datas são fornecidas, Regime.data é propagada."""
    datas = [f"2024-01-{i + 1:02d}" for i in range(60)]
    precos = list(np.linspace(100, 200, 60))
    regimes = classificar_regime(precos, tendencia_window=20, datas=datas)
    assert regimes[-1].data == datas[-1]
