# Otimização após validação (V6.2 ETAPA 7 item 18)

Motor: 5.2.0  
Treino: (2010, 2018)  OOS: (2019, 2026)  
Tentativas por arm: 5 (Optuna TPE vs aleatório, orçamentos iguais)

| Ativo | Estratégia | Arm | Params treino | OOS default | OOS melhor | OOS controle | OOS melhor sharpe | Trades | Custos caros | Sobrevive |
|-------|-----------|-----|---------------|-------------|------------|--------------|-------------------|--------|--------------|----------|
| ITUB4 | v6_exp_03_reversao_adaptativa | optuna | `{"window": 20, "vr_k": 1, "vr_limiar": 0.8311891079080594, "z_entrada": 2.0, "autocorr_limiar": 0.058245828039608386}` | -0.0538 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não |
| ITUB4 | v6_exp_02_momentum_risco | optuna | `{"horizonte": 30, "vol_janela": 40, "alvo_vol": 0.03195981825434215, "min_sharpe": 0.11973169683940732}` | -0.1039 | -0.0492 | -0.0931 | -0.34 | 64 | -0.1193 | não |
| PETR4 | v6_exp_03_reversao_adaptativa | optuna | `{"window": 20, "vr_k": 1, "vr_limiar": 0.8311891079080594, "z_entrada": 2.0, "autocorr_limiar": 0.058245828039608386}` | +0.0045 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não |
| PETR4 | v6_exp_02_momentum_risco | optuna | `{"horizonte": 30, "vol_janela": 40, "alvo_vol": 0.03195981825434215, "min_sharpe": 0.11973169683940732}` | -0.0975 | -0.0340 | -0.0781 | -0.16 | 58 | -0.0988 | não |

## Conclusão

- Seleção apenas no treino; OOS avaliado uma única vez por configuração.
- Penalidade de sensibilidade (±20%) e turnover no objetivo de treino.
- Orçamentos iguais Optuna vs aleatório; sem herança de fitness.
- Não se promove estratégia com OOS não positivo ou não sobrevivente a custos caros.
