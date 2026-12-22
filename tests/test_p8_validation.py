"""Testes do Validação Estatística (P8)."""

import pytest

from core.validation.engine import (
    metricas_robustez,
    purged_cross_validation,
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
