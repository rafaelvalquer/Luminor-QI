# Otimização comparativa V6.2 (ETAPA 7 item 18)

Motor: 5.1.0  
Treino: (2010, 2018)  OOS: (2019, 2026)  
Tentativas por arm: 20 (Optuna/NSGA-II/GA/aleatório/default)

| Ativo | Estratégia | Arm | score treino | nested treino | OOS ret | Trades | Custos caros | Sobrevive | Robusto | Estável | Classificação |
|-------|-----------|-----|--------------|---------------|---------|--------|--------------|----------|---------|---------|---------------|
| ITUB4 | v6_exp_03_reversao_adaptativa | optuna | +0.0000 | +0.0212 | +0.0000 | 0 | +0.0000 | não | não | não | SEM OPERAÇÕES |
| ITUB4 | v6_exp_03_reversao_adaptativa | nsga2 | +0.0000 | +0.0000 | +0.0000 | 0 | +0.0000 | não | sim | não | SEM OPERAÇÕES |
| ITUB4 | v6_exp_03_reversao_adaptativa | ga | +0.0000 | +0.0000 | +0.0000 | 0 | +0.0000 | não | sim | não | SEM OPERAÇÕES |
| ITUB4 | v6_exp_03_reversao_adaptativa | random | -0.0041 | +0.0239 | +0.0258 | 13 | +0.0097 | sim | sim | sim | INCONCLUSIVA |
| ITUB4 | v6_exp_03_reversao_adaptativa | default | -0.0085 | -0.1283 | -0.0567 | 26 | -0.0853 | não | sim | não | DESCARTADA |
| ITUB4 | v6_exp_02_momentum_risco | optuna | -0.0130 | -0.1549 | -0.0561 | 69 | -0.1309 | não | sim | não | DESCARTADA |
| ITUB4 | v6_exp_02_momentum_risco | nsga2 | -0.0133 | -0.1676 | -0.0650 | 74 | -0.1441 | não | sim | não | DESCARTADA |
| ITUB4 | v6_exp_02_momentum_risco | ga | -0.0143 | -0.1766 | -0.0961 | 91 | -0.1891 | não | sim | não | DESCARTADA |
| ITUB4 | v6_exp_02_momentum_risco | random | -0.0134 | -0.1697 | -0.0635 | 73 | -0.1417 | não | sim | não | DESCARTADA |
| ITUB4 | v6_exp_02_momentum_risco | default | -0.0164 | -0.2252 | -0.1066 | 97 | -0.2042 | não | sim | não | DESCARTADA |
| PETR4 | v6_exp_03_reversao_adaptativa | optuna | +0.0000 | -0.0647 | +0.0000 | 0 | +0.0000 | não | sim | não | SEM OPERAÇÕES |
| PETR4 | v6_exp_03_reversao_adaptativa | nsga2 | +0.0000 | +0.0000 | +0.0000 | 0 | +0.0000 | não | sim | não | SEM OPERAÇÕES |
| PETR4 | v6_exp_03_reversao_adaptativa | ga | +0.0000 | +0.0000 | +0.0000 | 0 | +0.0000 | não | sim | não | SEM OPERAÇÕES |
| PETR4 | v6_exp_03_reversao_adaptativa | random | -0.0084 | +0.0317 | +0.0011 | 9 | -0.0097 | não | sim | não | INCONCLUSIVA |
| PETR4 | v6_exp_03_reversao_adaptativa | default | -0.0152 | -0.2350 | -0.0114 | 26 | -0.0417 | não | não | não | DESCARTADA |
| PETR4 | v6_exp_02_momentum_risco | optuna | -0.0071 | +0.0914 | -0.0493 | 75 | -0.1309 | não | sim | não | DESCARTADA |
| PETR4 | v6_exp_02_momentum_risco | nsga2 | -0.0058 | +0.1165 | -0.0982 | 60 | -0.1602 | não | sim | não | DESCARTADA |
| PETR4 | v6_exp_02_momentum_risco | ga | -0.0175 | -0.0842 | -0.0548 | 107 | -0.1685 | não | sim | não | DESCARTADA |
| PETR4 | v6_exp_02_momentum_risco | random | -0.0129 | +0.1081 | -0.1282 | 94 | -0.2205 | não | sim | não | DESCARTADA |
| PETR4 | v6_exp_02_momentum_risco | default | -0.0120 | +0.1201 | -0.1328 | 97 | -0.2274 | não | sim | não | DESCARTADA |

## Melhor arm por (ativo, estratégia) com estabilidade

| Ativo | Estratégia | Melhor arm | OOS ret | Estáveis | Classificação |
|-------|-----------|-----------|---------|----------|---------------|
| ITUB4 | v6_exp_02_momentum_risco | optuna | -0.0561 | 0 | DESCARTADA |
| ITUB4 | v6_exp_03_reversao_adaptativa | random | +0.0258 | 1 | INCONCLUSIVA |
| PETR4 | v6_exp_02_momentum_risco | optuna | -0.0493 | 0 | DESCARTADA |
| PETR4 | v6_exp_03_reversao_adaptativa | random | +0.0011 | 0 | INCONCLUSIVA |

## Conclusão

- Seleção apenas no treino (walk-forward com sensibilidade/turnover); OOS único.
- Orçamentos iguais entre arms; NSGA-II/GA com população/gerações dentro do orçamento.
- Região robusta = perturbação ±20% não degrada > 5pp no OOS.
- Não se promove OOS não positivo ou não sobrevivente a custos caros.
