# AGENT_01_REPORT.md — Market Data / Corporate Actions

## Escopo
- Finalizar `ajustar_candle` com PIT, idempotência, preservação de original e fator inválido.
- Testes de múltiplos eventos, sequências, eventos futuros/sem procedência.

## Entregas
- `core/corporate_actions/engine.py`: `ajustar_candle`, `_calculadora_ajuste`, `_obter_factor`, `_verificar_pit`.
- `tests/test_p1_market_data.py`: classe `TestCorporateActionsMultipEventos` (7 testes).

## Resultados
- `pytest tests/test_p1_market_data.py -m unit`: 54 passed.
- `mypy core/corporate_actions/engine.py`: sem erros.
- `ruff check/format`: aprovado.

## Pendências
- Sequência A→B→A e eventos de ativos diferentes (a incluir).
- Persistência PostgreSQL de candles ajustados (a implementar).
- Calendário histórico B3 completo.