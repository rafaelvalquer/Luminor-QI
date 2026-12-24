# APM_STATUS.md — Adaptive Position Management Lab (V7.3)

## Arquitetura implementada (Etapa 1)
- Componentes (modulo `core/research/position_management/`):
  - `policies.py`: `ScaleOutPolicy`, `TrailingStopPolicy`, `BreakEvenPolicy`,
    `CapitalRecoveryPolicy`, `APMConfig`, e `GestorAPM` (acopla ao MotorExecucao via
    `executar(..., gestor=...)` — NAO cria motor independente).
  - `metrics.py`: MFE/MAE, capturado/devolvido, resumo/profit factor, eficiencia de
    saida, estados de ciclo de vida.
- MotorExecucao estendido (`core/execution/engine.py`): `_Estado.processar_parcial`
  (venda parcial reconciliada, nao excede disponivel, sem criar capital) e parametro
  `gestor=` chamado no bar apos stop/alvo, antes do sinal (causalidade).
- Causalidade: acoes usam dados do bar atual (fechamento/min/max), sem futuro;
  stop/execucao conservador em gaps. Testes adversariais.

## Testes (7/7) e integracao
- parcial reconciliado/limite, fracao da posicao original, trailing via ledger motivo,
  MFE/MAE/capturado, profit factor, eficiencia de saida, estados de ciclo de vida.
- Suiute: 745 pass, 4 PG-integracao (offline).

## CAMP-APM-B (paralelo) — resultado exploratorio (triage)
`scripts/camp_apm_parallel.py` (orquestrador, 16 workers): 25 tarefas, 5 ativos x 5
politicas, todos reconciliados. Acc medio (custos=0, entrada sempre-long, 2021-2026):
baseline −17.1%; scaleout_50 +6.8% (10 vendas parciais); recovery_50 −0.8%; trailing_5
−75.1% (churn/stop apertado — investigar). Ver `SCALE_OUT_RESULTS.md`.
- NAO e homologacao: custos=0, sem OOS/proventos/eventos, entrada simples.

## Proximos (Etapas 2-9)
- Pesquisar percentuais/alvos (continuos, ATR/vol), realizacoes multi-etapa, capital
  recovery real (nao 50% fixo), break-even financeiro com custos.
- Trailing: ATR/vol/regime, gaps, sequencia stop/alvo no mesmo candle (conservador/
  ambiguidade), sensibilidade a custos/turnover.
- First Passage Probability, optimal stopping (Snell/DP), Bayesian update (Brier/log loss/
  calibration), RL (experimental).
- Escalonamento (scale-in sem martingale), position sizing (Kelly/fractional/vol targeting),
  rotacao de capital (vantagem incremental), mudanca de exposicao.
- Paralelizar via orquestrador (tarefas independentes por ativo/politica).
