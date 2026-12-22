# AUDIT_REPORT.md — Auditoria Inicial

## Executado
- `git status`: branch main, 3 commits anteriores ao trabalho P4.
- Suíte: 122 testes passando.
- Mypy: engine P1, P2 e P3 sem erros; P4/P5 sem erros.
- Ruff check/format: aprovado nos arquivos modificados.

## Achados
- `ajustar_candle` agora valida PIT antes de aplicar, preserva original e é idempotente.
- Replay detecta dado futuro e divulgação posterior; snapshots atualizam data.
- Indicadores tratam casos de NaN (RSI/MFI com zero perdas) e WMA com pesos corretos.
- Backtest/Strategy Discovery com Optuna funcionam; testes passam.

## Riscos
- Persistência de checkpoints/replay e candles ajustados não implementada.
- Data Ingestion real (COTAHIST/DFP/etc.) não iniciada; apenas sintético.
- Market Regime avançado (CUSUM/HMM) pendente.
- Falta de testes A→B→A e ativos diferentes no P1.
- CLI de importação real ainda sem manifestos de fontes oficiais.