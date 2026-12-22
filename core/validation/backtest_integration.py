"""Integração Validação Estatística (P8) + Backtesting (P4/P5).

Aplica walk-forward temporal e purged cross-validation sobre a descoberta de
estratégia (Optuna + BacktestEngine), garantindo que parâmetros descobertos
em janelas de treino nunca vazem para janelas de teste.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import optuna

from core.backtesting.engine import BacktestEngine
from core.strategy_discovery.engine import _sma_crossover_signal
from core.validation.engine import (
    JanelaValidacao,
    metricas_robustez,
    purged_cross_validation,
)


@dataclass
class ResultadoValidacaoBacktest:
    """Resultado agregado de validação estatística sobre backtest."""

    janelas: list[JanelaValidacao] = field(default_factory=list)
    lucro_treino_por_janela: list[float] = field(default_factory=list)
    lucro_teste_por_janela: list[float] = field(default_factory=list)
    parametros_por_janela: list[dict[str, int]] = field(default_factory=list)
    metricas_robustez_treino: dict[str, float] = field(default_factory=dict)
    metricas_robustez_teste: dict[str, float] = field(default_factory=dict)
    lucro_treino_medio: float = 0.0
    lucro_teste_medio: float = 0.0
    overfitting_estimado: float = 0.0  # (treino - teste) / |treino|


@dataclass
class ResultadoPurgedCVBacktest:
    """Resultado agregado de purged cross-validation sobre backtest."""

    folds: list[tuple[list[int], list[int]]] = field(default_factory=list)
    lucro_por_fold: list[float] = field(default_factory=list)
    parametros_por_fold: list[dict[str, int]] = field(default_factory=list)
    metricas_robustez: dict[str, float] = field(default_factory=dict)
    lucro_medio: float = 0.0


def _backtest_lucro(
    close: list[float],
    window_fast: int,
    window_slow: int,
    capital_inicial: float = 1_000_000.0,
    taxa_corretagem: float = 0.0030,
    taxa_emolumentos: float = 0.0030,
    slippage: float = 0.0010,
) -> float:
    """Executa backtest de SMA crossover e retorna lucro percentual."""
    engine = BacktestEngine(
        capital_inicial=capital_inicial,
        taxa_corretagem=taxa_corretagem,
        taxa_emolumentos=taxa_emolumentos,
        slippage=slippage,
    )
    candles = [
        {
            "ticker": "SINTETICO",
            "data": 20240101 + i,
            "fechamento": float(p),
            "abertura": float(p),
            "maxima": float(p),
            "minima": float(p),
            "volume": 1000,
            "volume_financeiro": float(p) * 1000,
        }
        for i, p in enumerate(close)
    ]
    resultado = engine.executar(candles, _sma_crossover_signal(close, window_fast, window_slow))
    return resultado.lucro_pct


def _descobre_parametros(
    treino: list[float],
    n_trials: int = 30,
    seed: int = 42,
) -> dict[str, int]:
    """Descobre melhores parâmetros SMA (fast/slow) em série de treino."""
    estudo = optuna.create_study(
        direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed)
    )

    def objective(trial: optuna.Trial) -> float:
        wf = trial.suggest_int("window_fast", 2, 20)
        ws = trial.suggest_int("window_slow", 20, 100)
        if wf >= ws:
            return float("-inf")
        return _backtest_lucro(treino, wf, ws)

    estudo.optimize(objective, n_trials=n_trials)
    return {
        "window_fast": int(estudo.best_params["window_fast"]),
        "window_slow": int(estudo.best_params["window_slow"]),
    }


def walk_forward_backtest(
    close: Sequence[float],
    janela_treino: int = 60,
    janela_teste: int = 20,
    passo: int | None = None,
    n_trials: int = 30,
    seed: int = 42,
) -> ResultadoValidacaoBacktest:
    """Walk-forward sobre descoberta de estratégia + backtest.

    Para cada janela: descobre parâmetros no treino (causal), avalia lucro
    no teste (out-of-sample). Nunca há vazamento futuro.
    """
    resultado = ResultadoValidacaoBacktest()
    lucros_treino: list[float] = []
    lucros_teste: list[float] = []
    inicio = 0
    while inicio + janela_treino + janela_teste <= len(close):
        fim_treino = inicio + janela_treino
        inicio_teste = fim_treino
        fim_teste = inicio_teste + janela_teste
        janela = JanelaValidacao(
            inicio_treino=inicio,
            fim_treino=fim_treino,
            inicio_teste=inicio_teste,
            fim_teste=fim_teste,
        )
        resultado.janelas.append(janela)

        treino = list(close[inicio:fim_treino])
        teste = list(close[inicio_teste:fim_teste])

        # Descobre parâmetros apenas no treino
        parametros = _descobre_parametros(treino, n_trials=n_trials, seed=seed)
        resultado.parametros_por_janela.append(parametros)

        # Avalia treino (in-sample) e teste (out-of-sample) com mesmos parâmetros
        lucro_treino = _backtest_lucro(treino, parametros["window_fast"], parametros["window_slow"])
        lucro_teste = _backtest_lucro(teste, parametros["window_fast"], parametros["window_slow"])
        lucros_treino.append(lucro_treino)
        lucros_teste.append(lucro_teste)
        resultado.lucro_treino_por_janela.append(lucro_treino)
        resultado.lucro_teste_por_janela.append(lucro_teste)

        inicio += passo or janela_teste

    if lucros_treino:
        resultado.lucro_treino_medio = sum(lucros_treino) / len(lucros_treino)
        resultado.lucro_teste_medio = sum(lucros_teste) / len(lucros_teste)
        denominador = abs(resultado.lucro_treino_medio)
        resultado.overfitting_estimado = (
            (resultado.lucro_treino_medio - resultado.lucro_teste_medio) / denominador
            if denominador > 0
            else 0.0
        )
        resultado.metricas_robustez_treino = metricas_robustez(lucros_treino)
        resultado.metricas_robustez_teste = metricas_robustez(lucros_teste)

    return resultado


def purged_cv_backtest(
    close: Sequence[float],
    n_folds: int = 5,
    embargo: int = 5,
    n_trials: int = 30,
    seed: int = 42,
) -> ResultadoPurgedCVBacktest:
    """Purged cross-validation sobre descoberta de estratégia + backtest.

    Para cada fold: descobre parâmetros no treino (com purge/embargo), avalia
    no teste (out-of-sample).
    """
    n = len(close)
    folds = purged_cross_validation(n, n_folds=n_folds, embargo=embargo)
    resultado = ResultadoPurgedCVBacktest(folds=folds)
    lucros: list[float] = []
    for treino_idx, teste_idx in folds:
        treino = [close[i] for i in treino_idx]
        teste = [close[i] for i in teste_idx]
        parametros = _descobre_parametros(treino, n_trials=n_trials, seed=seed)
        resultado.parametros_por_fold.append(parametros)
        lucro = _backtest_lucro(teste, parametros["window_fast"], parametros["window_slow"])
        lucros.append(lucro)
        resultado.lucro_por_fold.append(lucro)
    if lucros:
        resultado.lucro_medio = sum(lucros) / len(lucros)
        resultado.metricas_robustez = metricas_robustez(lucros)
    return resultado


__all__ = [
    "ResultadoValidacaoBacktest",
    "ResultadoPurgedCVBacktest",
    "walk_forward_backtest",
    "purged_cv_backtest",
]
