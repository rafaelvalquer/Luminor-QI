# PARALLEL_RESEARCH_STATUS.md — Status do orquestrador (V7.3)

Orcamento global de workers (default 16; 4/8/12/16/24/32 configuraveis).
Thread limits OMP/OPENBLAS/MKL/NUMEXPR=1 para evitar oversubscription.
Deduplicacao por hash; isolamento de falha por tarefa; retry opcional;
persistencia JSON; checkpoint via salvar=. Ver orquestrador_paralelo.py.

## Verificacao 1/8/16

- equivalentes_todos: True

| workers | tempo_s | validas/min | n_ok | n_falhas | iguais_1worker |
|---|---|---|---|---|---|
| 1 | 0.0 | 23999999.935 | 13 | 0 | True |
| 8 | 1.949 | 400.162 | 13 | 0 | True |
| 16 | 2.188 | 356.44 | 13 | 0 | True |