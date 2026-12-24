# EXPERIMENT_THROUGHPUT.md — Verificacao paralela 1/8/16 (P19)

Tarefas financeiras deterministicas (APM config eval + backtest simples).
Objetivo: confirmar equivalencia de resultados e medir throughput/tempo.
Tarefas (com duplicatas): 17; dedupe via hash.

| workers | n_tarefas(dedup) | n_ok | n_falhas | tempo_s | validas/min | n_workers | iguais_1worker |
|---|---|---|---|---|---|---|---|
| 1 | 13 | 13 | 0 | 0.0 | 23999999.935 | 1 | True |
| 8 | 13 | 13 | 0 | 1.949 | 400.162 | 8 | True |
| 16 | 13 | 13 | 0 | 2.188 | 356.44 | 13 | True |

Equivalentes entre configs: True
## Nota (leitura correta)
- As tarefas e muito leves: o tempo e dominado pela SUBIDA dos processos (spawn Windows ~1-2s fixo),
  nao por execucao. Por isso 8/16 workers NAo mostram speedup aqui; isso e esperado e NAO indica degradacao.
- A garantia importante e a EQUIVALENCIA de resultados (1 vs 8 vs 16 = True). Para medir speedup real,
  seriam necessarias tarefas mais pesadas (fora do escopo desta verificacao curta).
- n_workers=13 em 16 workers = clamped por min(16, n_dedup=13).
