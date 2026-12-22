# AGENT_06_REPORT.md — Backtesting & Strategy Discovery (P4/P5)

## Escopo
- Unificar Strategy Discovery com o motor oficial de Backtesting (BacktestEngine).
- Eliminar simulação financeira independente; usar lucro LÍQUIDO (custos/slippage).

## Entregas
- `core/strategy_discovery/engine.py`: `discover_sma_crossover` usa `BacktestEngine` com candles sintéticos e sinal causal; objective = `lucro_pct`.
- `core/backtesting/engine.py`: contabilidade com caixa/posição, custos, slippage, stops/alvos.

## Testes
- `tests/test_p4_backtest_discovery.py`: 3 testes (compra/venda, sem posição permanente, Optuna via BacktestEngine).

## Resultados
- `pytest tests/test_p4_backtest_discovery.py`: 3 passed.
- `mypy core/strategy_discovery`: sem erros.
- `ruff check/format`: aprovado.

## Pendências
- Métricas completas (CAGR, Sharpe, Sortino, Calmar, MDD, Profit Factor, etc.).
- Walk-forward, purging/embargo, controle de múltiplos testes, seeds reproduzíveis.
- Integração com Statistical Validation Engine.
- Integração com dados reais (COTAHIST).