# Relatorio Quantitativo — Campanha EXP-A

Gerado em: 2026-12-23T08:37:16.830772
Commit: 855090e7dfa6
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

## Contagens científicas

- Experimentos: 25
- Resultados finais: 11
- Candidatos avaliados (treino): 2236
  - validos (treino): 630
  - sem_operacoes (treino): 103
  - invalidos (treino): 1492
  - rejeitados (treino): 11
- Homologacoes (teste final intocado): 22
  - homologados: 0

## Resultados por ativo e periodo

| Ativo | Periodo | Retorno Liq | Sharpe | MDD | N Ops | Homologado | DSR | PBO | Motivos |
|-------|---------|-------------|--------|-----|-------|------------|-----|-----|---------|
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 6.2323954112923265e-109 | indisponivel | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 |  | -0.0024 | -0.411 | 0.0130 | 2 | Nao | 1.0564073503855077e-152 | indisponivel | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-0.41; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| BBAS3 |  | -0.0152 | -3.211 | 0.0159 | 2 | Nao | 0.0 | indisponivel | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-3.18; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| PETR4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 6.2323954112923265e-109 | indisponivel | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| PETR4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 6.2323954112923265e-109 | indisponivel | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 4.347349059063176e-20 | 0.6071428571428571 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_above:0.607; p_valor_corrigido_nao_disponivel |
| VALE3 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 6.2323954112923265e-109 | indisponivel | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| WEGE3 |  | -0.0106 | -2.484 | 0.0120 | 4 | Nao | 0.0 | indisponivel | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-2.46; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 1.485307311564354e-19 | 0.19047619047619047 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_nao_disponivel |
| WEGE3 |  | 0.0002 | 0.292 | 0.0056 | 2 | Nao | 3.369999015187817e-92 | indisponivel | sharpe_teste_below:0.29; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| BBAS3 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 2.499099043631647e-08 | indisponivel | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| PETR4 | exp_PETR4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| PETR4 | exp_PETR4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| VALE3 | exp_VALE3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| VALE3 | exp_VALE3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| WEGE3 | exp_WEGE3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| ITUB4 | exp_ITUB4_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| WEGE3 | exp_WEGE3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_bh_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |
| BBAS3 | exp_BBAS3_v5 | ERRO | — | — | — | — | — | — | incompleto (sem resultado final) |

## Conclusoes científicas

- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.
- Resultados negativos sao preservados como conhecimento cientifico.
- O teste final reservado nunca alimentou qualquer geracao de otimizacao.
- Metricas ausentes sao registradas como indisponivel, nunca como zero.

## Proximas hipoteses de pesquisa

- Expandir para o universo de 20 ativos (EXP-B).
- Investigar especializacao por setor e regime de mercado.
- Combinar indicadores (ensemble) e validar fora da amostra.
