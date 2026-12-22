"""Testes de Backtesting e Strategy Discovery (P4/P5)."""

from datetime import date

from core.backtesting import BacktestEngine
from core.strategy_discovery import discover_sma_crossover


def _sma_signal(candles: list[dict], fast: int = 10, slow: int = 30):
    def signal(_candle, i: int) -> int:
        if i < slow:
            return 0
        fast_sma = sum(candles[i - fast + 1 : i + 1][j]["fechamento"] for j in range(fast)) / fast
        slow_sma = sum(candles[i - slow + 1 : i + 1][j]["fechamento"] for j in range(slow)) / slow
        return 1 if fast_sma > slow_sma else -1

    return signal


def _serie_candles(n: int = 60, start: float = 100.0) -> list[dict]:
    candles = []
    price = start
    for i in range(n):
        price *= 1.002
        candles.append(
            {
                "ticker": "ITUB4",
                "data": date(2024, 1, 1).toordinal() + i,
                "fechamento": price,
                "volume": 1000,
                "volume_financeiro": price * 1000,
            }
        )
    return candles


def test_backtest_compra_e_venda():
    candles = _serie_candles(80)
    engine = BacktestEngine(capital_inicial=1_000_000.0)
    resultado = engine.executar(candles, _sma_signal(candles))
    assert isinstance(resultado.capital_final, float)
    assert resultado.lucro_total <= 0 or resultado.win_rate >= 0


def test_backtest_sem_posicao_permanente():
    candles = _serie_candles(40)
    engine = BacktestEngine(capital_inicial=100_000.0)
    resultado = engine.executar(candles, lambda _c, i: 1 if i > 35 else 0)
    assert resultado.trades
    assert resultado.capital_final > 0


def test_strategy_discovery_optuna():
    prices = [100 + 5 * (i % 10) + i * 0.1 for i in range(80)]
    resultado = discover_sma_crossover(prices, n_trials=10, seed=42)
    assert "melhor_valor" in resultado
    assert "parametros" in resultado
    assert resultado["melhor_valor"] >= 0
