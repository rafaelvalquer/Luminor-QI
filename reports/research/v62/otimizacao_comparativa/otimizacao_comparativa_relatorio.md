# Otimização comparativa V6.2 (ETAPA 7 item 18)

Motor: 5.1.0  
Treino: (2010, 2018)  OOS: (2019, 2026)  
Tentativas por arm: 20 (Optuna/NSGA-II/GA/aleatório/default)

| Ativo | Estratégia | Arm | score treino | OOS ret | OOS sharpe | Trades | Custos caros | Sobrevive | Robusto |
|-------|-----------|-----|--------------|---------|------------|--------|--------------|----------|---------|
| ITUB4 | v6_exp_03_reversao_adaptativa | optuna | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| ITUB4 | v6_exp_03_reversao_adaptativa | nsga2 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| ITUB4 | v6_exp_03_reversao_adaptativa | ga | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| ITUB4 | v6_exp_03_reversao_adaptativa | random | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| ITUB4 | v6_exp_03_reversao_adaptativa | default | -0.0085 | -0.0567 | -0.46 | 26 | -0.0853 | não | sim |
| ITUB4 | v6_exp_02_momentum_risco | optuna | -0.0130 | -0.0561 | -0.34 | 69 | -0.1309 | não | sim |
| ITUB4 | v6_exp_02_momentum_risco | nsga2 | -0.0131 | -0.0627 | -0.38 | 72 | -0.1400 | não | sim |
| ITUB4 | v6_exp_02_momentum_risco | ga | -0.0125 | -0.0553 | -0.33 | 67 | -0.1280 | não | sim |
| ITUB4 | v6_exp_02_momentum_risco | random | -0.0133 | -0.0643 | -0.39 | 73 | -0.1425 | não | sim |
| ITUB4 | v6_exp_02_momentum_risco | default | -0.0164 | -0.1066 | -0.65 | 97 | -0.2042 | não | sim |
| PETR4 | v6_exp_03_reversao_adaptativa | optuna | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| PETR4 | v6_exp_03_reversao_adaptativa | nsga2 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| PETR4 | v6_exp_03_reversao_adaptativa | ga | +0.0005 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| PETR4 | v6_exp_03_reversao_adaptativa | random | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não | sim |
| PETR4 | v6_exp_03_reversao_adaptativa | default | -0.0165 | -0.0114 | -0.05 | 26 | -0.0417 | não | não |
| PETR4 | v6_exp_02_momentum_risco | optuna | -0.0071 | -0.0493 | -0.20 | 75 | -0.1309 | não | sim |
| PETR4 | v6_exp_02_momentum_risco | nsga2 | -0.0058 | -0.0982 | -0.42 | 60 | -0.1602 | não | sim |
| PETR4 | v6_exp_02_momentum_risco | ga | -0.0067 | -0.0515 | -0.21 | 69 | -0.1266 | não | sim |
| PETR4 | v6_exp_02_momentum_risco | random | -0.0061 | -0.0841 | -0.35 | 62 | -0.1492 | não | sim |
| PETR4 | v6_exp_02_momentum_risco | default | -0.0120 | -0.1328 | -0.62 | 97 | -0.2274 | não | sim |

## Conclusão

- Seleção apenas no treino (walk-forward com sensibilidade/turnover); OOS único.
- Orçamentos iguais entre arms; NSGA-II/GA com população/gerações dentro do orçamento.
- Região robusta = perturbação ±20% não degrada > 5pp no OOS.
- Não se promove OOS não positivo ou não sobrevivente a custos caros.
