"""Strategy Discovery Engine (P5)."""

from __future__ import annotations

from typing import Any

import optuna


def _backtest_sma_crossover(
    close: list[float],
    window_fast: int,
    window_slow: int,
    capital_inicial: float = 1_000_000.0,
) -> float:
    """Backtest simples de cruzamento de SMAs, retorna lucro percentual."""
    if window_fast >= window_slow or window_fast <= 0 or window_slow <= 0:
        return 0.0
    capital = capital_inicial
    posicao: float = 0.0
    for i in range(window_slow, len(close)):
        fast = sum(close[i - window_fast + 1 : i + 1]) / window_fast
        slow = sum(close[i - window_slow + 1 : i + 1]) / window_slow
        if fast > slow and posicao == 0:
            posicao = capital * 0.10 / close[i]
        elif fast < slow and posicao > 0:
            valor = posicao * close[i]
            custo = valor * 0.0060
            capital += valor - custo
            posicao = 0
    if posicao > 0:
        capital += posicao * close[-1]
    return (capital / capital_inicial - 1) * 100


def discover_sma_crossover(
    close: list[float],
    n_trials: int = 50,
    seed: int = 42,
) -> dict[str, Any]:
    """Descobre os melhores parâmetros de SMA fast/slow com Optuna.

    Retorna dicionário com melhor valor, parâmetros e histórico.
    """
    if len(close) < 30:
        raise ValueError("Serie curta demais para strategy discovery")

    def objective(trial: optuna.Trial) -> float:
        window_fast = trial.suggest_int("window_fast", 2, 20)
        window_slow = trial.suggest_int("window_slow", 20, 100)
        return _backtest_sma_crossover(close, window_fast, window_slow)

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=n_trials)

    return {
        "melhor_valor": study.best_value,
        "parametros": study.best_params,
        "n_trials": n_trials,
        "estudo": study,
    }


__all__ = ["discover_sma_crossover"]
