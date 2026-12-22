# AGENT_01_REPORT.md — Market Data / Corporate Actions

## Escopo
- Finalizar `ajustar_candle` com PIT, idempotência, preservação de original e fator inválido.
- Testes de múltiplos eventos, sequências, eventos futuros/sem procedência.

## Entregas
- `core/corporate_actions/engine.py`: `ajustar_candle`, `_calculadora_ajuste`, `_obter_factor`, `_verificar_pit`.
- `tests/test_p1_market_data.py`: `TestCorporateActionsMultipEventos` (7 testes), `TestCorporateActionsSequencias` (2 testes) e persistência de candle ajustado no PostgreSQL.
- `TestPostgreSQLIntegracao::test_criar_e_obter_candle_ajustado`.

## Resultados
- `pytest tests/test_p1_market_data.py -m unit`: 56 passed.
- `mypy core/corporate_actions/engine.py`: sem erros.
- `ruff check/format`: aprovado.

## Pendências
- Calendário histórico B3 completo.