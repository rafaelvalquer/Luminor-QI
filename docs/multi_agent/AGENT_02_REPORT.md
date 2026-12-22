# AGENT_02_REPORT.md — Historical Market Replay

## Escopo
- Relógio histórico, snapshots, determinismo, bloqueio de futuro, quarentena STRICT.

## Entregas
- `core/historical_replay/engine.py`: `ReplayClock`, `Snapshot`, `ReplayResultado`, `ReplayEngine`.
- `tests/test_p2_historical_replay.py`: 7 testes (6 unit + 1 integração).

## Resultados
- `pytest tests/test_p2_historical_replay.py`: 9 passed (inclui equivalência contínua vs retomada).
- `pytest tests/test_lookahead_bias.py`: 5 passed (adversariais).
- `mypy core/historical_replay`: sem erros.
- `ruff check/format`: aprovado.

## Pendências
- Checkpoint com estado de estratégia/carteira/indicadores incrementais/Seeds (hoje posicao_estrategia/estado_original_dados vazios) e hash de integridade.
- Relógio com timezone explícito e calendário histórico B3 completo.
- Testes de retomada em múltiplos pontos e falha de checkpoint corrompido.