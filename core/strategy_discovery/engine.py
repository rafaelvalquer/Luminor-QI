"""Strategy Discovery Engine (P5).

Integra Optuna ao motor oficial de Backtesting (BacktestEngine), eliminando
simulação financeira independente e garantindo contabilidade consistente
(conservação de caixa, custos, slippage).
"""

from __future__ import annotations

from typing import Any, Callable, Sequence

import optuna

from core.backtesting.engine import BacktestEngine


def _sma_crossover_signal(
    close: Sequence[float],
    window_fast: int,
    window_slow: int,
) -> Callable[[dict[str, Any], int], int]:
    """Retorna função de sinal (candle, índice) -> 1 (compra), -1 (venda), 0 (neutro).

    O sinal usa apenas dados até o índice atual (causal). O motor de backtest
    aplica o sinal no fechamento do candle com custos/slippage configuráveis.
    """
    if window_fast >= window_slow or window_fast <= 0 or window_slow <= 0:
        raise ValueError("Parâmetros de SMA inválidos")

    def signal(candle: dict[str, Any], idx: int) -> int:
        # Só avalia a partir do warm-up do SMA lento (causal: só passado)
        if idx < window_slow - 1:
            return 0
        f = sum(close[idx - window_fast + 1 : idx + 1]) / window_fast
        s = sum(close[idx - window_slow + 1 : idx + 1]) / window_slow
        if f > s:
            return 1
        if f < s:
            return -1
        return 0

    return signal


def discover_sma_crossover(
    close: Sequence[float],
    n_trials: int = 50,
    seed: int = 42,
    capital_inicial: float = 1_000_000.0,
    taxa_corretagem: float = 0.0030,
    taxa_emolumentos: float = 0.0030,
    slippage: float = 0.0010,
) -> dict[str, Any]:
    """Descobre os melhores parâmetros de SMA fast/slow com Optuna e BacktestEngine.

    O objetivo é o lucro percentual LÍQUIDO (após custos/slippage).
    """
    if len(close) < 30:
        raise ValueError("Serie curta demais para strategy discovery")

    def objective(trial: optuna.Trial) -> float:
        window_fast = trial.suggest_int("window_fast", 2, 20)
        window_slow = trial.suggest_int("window_slow", 20, 100)
        if window_fast >= window_slow:
            return float("-inf")

        engine = BacktestEngine(
            capital_inicial=capital_inicial,
            taxa_corretagem=taxa_corretagem,
            taxa_emolumentos=taxa_emolumentos,
            slippage=slippage,
        )
        # Constrói candles sintéticos a partir da série de preços (fechamento)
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

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(objective, n_trials=n_trials)

    return {
        "melhor_valor": study.best_value,
        "parametros": study.best_params,
        "n_trials": n_trials,
        "estudo": study,
    }


__all__ = ["discover_sma_crossover"]
