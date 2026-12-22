# AGENT_02_REPORT.md — Historical Market Replay

## Escopo
- Relógio histórico, snapshots, determinismo, bloqueio de futuro, quarentena STRICT.

## Entregas
- `core/historical_replay/engine.py`: `ReplayClock`, `Snapshot`, `ReplayResultado`, `ReplayEngine`.
- `tests/test_p2_historical_replay.py`: 7 testes (6 unit + 1 integração).

## Resultados
- `pytest tests/test_p2_historical_replay.py`: 7 passed.
- `mypy core/historical_replay/engine.py`: sem erros.
- `ruff check/format`: aprovado.

## Pendências
- Retomada/checkpoints persistidos em DB.
- Suporte intradiário e timezone explícito.
- Testes adversários: fechamento antes do encerramento, revisões posteriores.