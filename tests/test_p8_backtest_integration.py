"""Testes de integração Validação Estatística (P8) + Backtesting (P4/P5)."""

from core.validation.backtest_integration import (
    ResultadoPurgedCVBacktest,
    ResultadoValidacaoBacktest,
    purged_cv_backtest,
    walk_forward_backtest,
)


def _serie_tendencia_alta(n: int = 120, start: float = 100.0) -> list[float]:
    """Série com tendência de alta consistente (SMA crossover deve lucrar)."""
    return [start + i * 0.5 for i in range(n)]


def test_walk_forward_backtest_sem_vazamento():
    """Walk-forward: treino e teste são disjuntos, teste após treino."""
    close = _serie_tendencia_alta(120)
    resultado = walk_forward_backtest(
        close, janela_treino=40, janela_teste=20, passo=20, n_trials=10, seed=42
    )
    assert isinstance(resultado, ResultadoValidacaoBacktest)
    assert len(resultado.janelas) > 0
    for janela in resultado.janelas:
        assert janela.inicio_teste == janela.fim_treino  # teste após treino
        assert janela.fim_teste > janela.inicio_teste
    assert len(resultado.parametros_por_janela) == len(resultado.janelas)
    assert len(resultado.lucro_treino_por_janela) == len(resultado.janelas)
    assert len(resultado.lucro_teste_por_janela) == len(resultado.janelas)


def test_walk_forward_backtest_parametros_causal():
    """Parâmetros descobertos no treino são aplicados ao teste (sem futuro no treino)."""
    close = _serie_tendencia_alta(100)
    resultado = walk_forward_backtest(
        close, janela_treino=30, janela_teste=10, passo=10, n_trials=10, seed=42
    )
    for p in resultado.parametros_por_janela:
        assert "window_fast" in p and "window_slow" in p
        assert p["window_fast"] < p["window_slow"]


def test_walk_forward_backtest_metricas_robustez():
    """Métricas de robustez são calculadas para treino e teste."""
    close = _serie_tendencia_alta(100)
    resultado = walk_forward_backtest(
        close, janela_treino=30, janela_teste=10, passo=10, n_trials=10, seed=42
    )
    assert "media" in resultado.metricas_robustez_treino
    assert "media" in resultado.metricas_robustez_teste
    assert "desvio" in resultado.metricas_robustez_teste


def test_walk_forward_backtest_overfitting():
    """Overfitting estimado é calculado (treino vs teste)."""
    close = _serie_tendencia_alta(100)
    resultado = walk_forward_backtest(
        close, janela_treino=30, janela_teste=10, passo=10, n_trials=10, seed=42
    )
    assert isinstance(resultado.overfitting_estimado, float)


def test_purged_cv_backtest_folds_disjoint():
    """Purged CV: folds de treino e teste são disjuntos."""
    close = _serie_tendencia_alta(100)
    resultado = purged_cv_backtest(close, n_folds=4, embargo=5, n_trials=10, seed=42)
    assert isinstance(resultado, ResultadoPurgedCVBacktest)
    assert len(resultado.folds) > 0
    for treino, teste in resultado.folds:
        assert set(treino).isdisjoint(set(teste))


def test_purged_cv_backtest_parametros_validos():
    """Parâmetros por fold são válidos (fast < slow)."""
    close = _serie_tendencia_alta(100)
    resultado = purged_cv_backtest(close, n_folds=4, embargo=5, n_trials=10, seed=42)
    for p in resultado.parametros_por_fold:
        assert p["window_fast"] < p["window_slow"]


def test_purged_cv_backtest_metricas_robustez():
    """Métricas de robustez são calculadas para purged CV."""
    close = _serie_tendencia_alta(100)
    resultado = purged_cv_backtest(close, n_folds=4, embargo=5, n_trials=10, seed=42)
    assert "media" in resultado.metricas_robustez
    assert "desvio" in resultado.metricas_robustez
    assert "minimo" in resultado.metricas_robustez
    assert "maximo" in resultado.metricas_robustez


def test_purged_cv_backtest_serie_curta():
    """Série curta com poucos folds não falha."""
    close = _serie_tendencia_alta(30)
    resultado = purged_cv_backtest(close, n_folds=3, embargo=2, n_trials=5, seed=42)
    # Pode não haver folds válidos se n < n_folds ou folds vazios
    assert isinstance(resultado.lucro_medio, float)
