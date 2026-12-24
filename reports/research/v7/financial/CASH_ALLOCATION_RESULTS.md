# CASH_ALLOCATION_RESULTS.md — Alocacao e capital ocioso (ETAPA 3)

Referencias: precos COTAHIST brutos (sem proventos/eventos corretidos — ver DATA_INTEGRITY.md). Caixa: **Meta Selic (SGS 432) como referencia**, NAO e rendimento recebido nem CDI (CDI/Selic diario 11/12 nao confiaveis; ver SGS_AUDIT.md).

| exposicao | politica caixa | retorno_accum | exp_media | tempo_fora |
|---|---|---|---|---|
| 0% | caixa=0 | +0.0000 | 0.00 | 1.00 |
| 0% | caixa=meta100 | +0.9137 | 0.00 | 1.00 |
| 0% | caixa=meta90 | +0.7995 | 0.00 | 1.00 |
| 25% | caixa=0 | +0.0230 | 0.25 | 0.00 |
| 25% | caixa=meta100 | +0.6645 | 0.25 | 0.00 |
| 25% | caixa=meta90 | +0.5895 | 0.25 | 0.00 |
| 50% | caixa=0 | +0.0309 | 0.50 | 0.00 |
| 50% | caixa=meta100 | +0.4261 | 0.50 | 0.00 |
| 50% | caixa=meta90 | +0.3829 | 0.50 | 0.00 |
| 75% | caixa=0 | +0.0230 | 0.75 | 0.00 |
| 75% | caixa=meta100 | +0.2032 | 0.75 | 0.00 |
| 75% | caixa=meta90 | +0.1849 | 0.75 | 0.00 |
| 100% | caixa=0 | -0.0002 | 1.00 | 0.00 |
| 100% | caixa=meta100 | -0.0002 | 1.00 | 0.00 |
| 100% | caixa=meta90 | -0.0002 | 1.00 | 0.00 |

## Decisao (vantagem = retorno_liq - cdi - penalidade_risco)

| ret_liq | cdi | risco | vantagem | exposicao |
|---|---|---|---|---|
| 0.15 | 0.13 | 0.02 | -0.0000 | 0.00 |
| 0.10 | 0.13 | 0.01 | -0.0400 | 0.00 |
| 0.05 | 0.13 | 0.02 | -0.1000 | 0.00 |
| 0.20 | 0.13 | 0.05 | +0.0200 | 0.40 |

Observacao: exposicao 0% com caixa remunerado deve ser ~ taxa da referencia (nao CDI); nao remuneracao em dobro (testado).
