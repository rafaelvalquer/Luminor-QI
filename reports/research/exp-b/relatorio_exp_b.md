# Relatorio Quantitativo - Campanha EXP-B (Lote 1 e Lote 2)

Gerado em: 2026-12-23T11:57:18.218259
Commit relatorio: 4970bc6a429b

## Escopo

- Ativos: ABEV3, BBAS3, BBDC4, BBSE3, CPFE3, EGIE3, EMBR3, FLRY3, ITUB4, KLBN4, LEVE3, MDIA3, PETR4, PSSA3, SANB11, SAPR4, SBSP3, TAEE4, VALE3, WEGE3
- Periodos: 2019-2022
- Parametros: pop=8, geracoes=4, paciencia=3, historico_ini=2019
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV
- max_workers: 4 (limite de memoria)
- Correcao aplicada: avaliar_teste_intocado agora recebe historico_candles

## Contagens cientificas

- Experimentos: 40
- Resultados finais: 20
- Candidatos avaliados (treino): 787
  - validos (treino): 327
  - sem_operacoes (treino): 188
  - invalidos (treino): 252
  - rejeitados (treino): 20
- Homologacoes (teste final intocado): 40
  - homologados: 0

## Resultados por ativo e periodo

| Ativo | Periodo | Retorno Liq | Sharpe | MDD | N Ops | Homologado | DSR | PBO | Motivos |
|-------|---------|-------------|--------|-----|-------|------------|-----|-----|---------|
| ITUB4 | 2019-2022 | -0.0105 | -2.082 | 0.0162 | 2 | Nao | 1.675279876623836e-299 | 0.623015873015873 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-2.06; dsr_below:0.000; pbo_above:0.623; p_valor_corrigido_above:1.0000 |
| BBAS3 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.0003666508703322867 | 0.46825396825396826 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| PETR4 | 2019-2022 | -0.0080 | -0.999 | 0.0205 | 2 | Nao | 1.1426900814487005e-36 | 0.5952380952380952 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-0.99; dsr_below:0.000; pbo_above:0.595; p_valor_corrigido_above:1.0000 |
| VALE3 | 2019-2022 | 0.0008 | 0.160 | 0.0099 | 2 | Nao | 2.728732878717434e-08 | 0.49603174603174605 | sharpe_teste_below:0.16; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| WEGE3 | 2019-2022 | 0.0138 | 1.565 | 0.0149 | 2 | Nao | 1.0 | 0.8412698412698413 | pbo_above:0.841; p_valor_corrigido_above:1.0000 |
| BBDC4 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 8.408493835920962e-16 | 0.21825396825396826 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| SANB11 | 2019-2022 | 0.0003 | 0.105 | 0.0020 | 2 | Nao | 8.73156582098295e-06 | 0.2222222222222222 | sharpe_teste_below:0.10; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| TAEE4 | 2019-2022 | -0.0027 | -0.976 | 0.0069 | 2 | Nao | 2.3451726333338828e-43 | 0.19047619047619047 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-0.97; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| EGIE3 | 2019-2022 | 0.0009 | 0.977 | 0.0015 | 2 | Nao | 0.7392552126788249 | 0.11904761904761904 | dsr_below:0.739; p_valor_corrigido_above:1.0000 |
| CPFE3 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 9.76080484441629e-06 | 0.11904761904761904 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| SAPR4 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 6.846434162263953e-07 | 0.5595238095238095 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_above:0.560; p_valor_corrigido_above:1.0000 |
| SBSP3 | 2019-2022 | -0.0017 | -0.248 | 0.0120 | 2 | Nao | 2.6174931195801697e-08 | 0.8690476190476191 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-0.25; dsr_below:0.000; pbo_above:0.869; p_valor_corrigido_above:1.0000 |
| LEVE3 | 2019-2022 | 0.0166 | 1.834 | 0.0152 | 2 | Nao | 1.0 | 0.5595238095238095 | pbo_above:0.560; p_valor_corrigido_above:1.0000 |
| EMBR3 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 5.902550703792492e-12 | 0.24603174603174602 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| KLBN4 | 2019-2022 | -0.0092 | -1.900 | 0.0178 | 2 | Nao | 8.721373987398335e-177 | 0.5634920634920635 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-1.88; dsr_below:0.000; pbo_above:0.563; p_valor_corrigido_above:1.0000 |
| MDIA3 | 2019-2022 | -0.0114 | -1.519 | 0.0191 | 2 | Nao | 8.96729983207235e-118 | 0.39285714285714285 | retorno_liquido_negativo_no_teste_final; sharpe_teste_below:-1.51; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| ABEV3 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 1.1209946571931987e-05 | 0.4722222222222222 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; p_valor_corrigido_above:1.0000 |
| PSSA3 | 2019-2022 | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 4.0047692939933477e-07 | 0.7579365079365079 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_above:0.758; p_valor_corrigido_above:1.0000 |
| BBSE3 | 2019-2022 | 0.0129 | 2.098 | 0.0061 | 6 | Nao | 1.0 | 0.5952380952380952 | pbo_above:0.595; p_valor_corrigido_above:1.0000 |
| FLRY3 | 2019-2022 | 0.0026 | -0.217 | 0.0050 | 2 | Nao | 3.8139252483991115e-08 | 0.9285714285714286 | sharpe_teste_below:-0.22; dsr_below:0.000; pbo_above:0.929; p_valor_corrigido_above:1.0000 |

## Conclusoes cientificas

- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.
- Resultados negativos sao preservados como conhecimento cientifico.
- O teste final reservado nunca alimentou qualquer geracao de otimizacao.
- Metricas ausentes sao registradas como indisponivel, nunca como zero.

## Proximas hipoteses de pesquisa

- Expandir para parametros maiores (pop=16/gen=10) para melhor cobertura.
- Investigar especializacao por setor e regime de mercado.
- Combinar indicadores (ensemble) e validar fora da amostra.
