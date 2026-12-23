# Relatorio Quantitativo — Campanha EXP-A

Gerado em: 2026-12-23T08:26:21.318573
Commit: desconhecido
Seed: 42

## Universo de ativos

ITUB4, BBAS3, PETR4, VALE3, WEGE3

## Parametros da campanha EXP-A

- Populacao: 32
- Geracoes: 20
- Janela teste final: 60 candles (intocado)
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV
- max_workers: 4 (limite de memoria)

## Resultados por ativo e periodo

| Ativo | Periodo | Retorno Liq | Sharpe | MDD | N Ops | Homologado | DSR | PBO | Motivos |
|-------|---------|-------------|--------|-----|-------|------------|-----|-----|---------|
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-0.41; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| BBAS3 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-3.18; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| PETR4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| PETR4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.607 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_above:0.607; p_valor_corrigido_nao_disponivel |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| PETR4 | exp_PETR4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| PETR4 | exp_PETR4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| VALE3 | exp_VALE3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| VALE3 | exp_VALE3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |

## Conclusoes científicas

- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.
- Resultados negativos sao preservados como conhecimento cientifico.
- O teste final reservado nunca alimentou qualquer geracao de otimizacao.

## Proximas hipoteses de pesquisa

- Expandir para o universo de 20 ativos (EXP-B).
- Investigar especializacao por setor e regime de mercado.
- Combinar indicadores (ensemble) e validar fora da amostra.
