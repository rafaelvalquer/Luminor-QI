# Validação Temporal QDL-V6.2 (ETAPA 6 item 16)

Motor: 5.1.0  
Ativos: ITUB4, BBAS3, PETR4, VALE3, WEGE3, SAPR4
min_train: [126, 252, 504]  
janela_teste: 126  
passo: 63  
embargo: 5

## Resumo por estratégia (configs walk-forward)

| Estratégia | Configs | Média retorno composto | Configs + | Configs > B&H | Sobrevive custos caros | Classificação |
|-----------|--------|------------------------|----------|---------------|----------------------|---------------|
| H-26-volume-real | 36 | -0.1759 | 0 | 22 | 0 | DESCARTADA |
| v6_exp_01_reversao_robusta | 36 | -0.2801 | 0 | 16 | 0 | DESCARTADA |
| v6_exp_02_momentum_risco | 36 | -0.2967 | 0 | 20 | 0 | DESCARTADA |
| v6_exp_03_reversao_adaptativa | 36 | -0.1484 | 0 | 22 | 0 | DESCARTADA |
| v6_exp_15_adaptativo_nao_operar | 36 | -0.1815 | 0 | 20 | 0 | DESCARTADA |

## Notas

- Expanding/rolling com embargo de barras entre treino e teste; execução apenas na janela de teste.
- Janelas de treino 60/126/252/504 quando dados permitirem.
- B&H na mesma janela de teste como referência.
- Custos caros (0,5%/0,5%) só avaliados quando OOS composto > 0.
- 0 PROMISSORA/HOMOLOGADA esperada a menos que haja consistência e sobrevivência a custos.
