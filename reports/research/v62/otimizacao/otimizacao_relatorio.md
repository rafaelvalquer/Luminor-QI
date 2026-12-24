# Otimização após validação (V6.2 ETAPA 7 item 18)

Motor: 5.1.0  
Treino: (2010, 2018)  OOS: (2019, 2026)  
Tentativas por arm: 25 (Optuna TPE vs aleatório, orçamentos iguais)

| Ativo | Estratégia | Arm | Params treino | OOS default | OOS melhor | OOS controle | OOS melhor sharpe | Trades | Custos caros | Sobrevive |
|-------|-----------|-----|---------------|-------------|------------|--------------|-------------------|--------|--------------|----------|
| ITUB4 | v6_exp_03_reversao_adaptativa | optuna | `{"window": 20, "vr_k": 1, "vr_limiar": 0.8311891079080594, "z_entrada": 2.0, "autocorr_limiar": 0.058245828039608386}` | -0.0567 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não |
| ITUB4 | v6_exp_02_momentum_risco | optuna | `{"horizonte": 30, "vol_janela": 30, "alvo_vol": 0.032867015891287314, "min_sharpe": 0.18914029116193315}` | -0.1066 | -0.0529 | -0.0733 | -0.32 | 64 | -0.1226 | não |
| PETR4 | v6_exp_03_reversao_adaptativa | optuna | `{"window": 20, "vr_k": 1, "vr_limiar": 0.8311891079080594, "z_entrada": 2.0, "autocorr_limiar": 0.058245828039608386}` | -0.0114 | +0.0000 | +0.0000 | 0.00 | 0 | +0.0000 | não |
| PETR4 | v6_exp_02_momentum_risco | optuna | `{"horizonte": 30, "vol_janela": 20, "alvo_vol": 0.025787952261860887, "min_sharpe": 0.19185634432963644}` | -0.1328 | -0.0464 | -0.0888 | -0.19 | 69 | -0.1220 | não |

## Conclusão

- Seleção apenas no treino; OOS avaliado uma única vez por configuração.
- Penalidade de sensibilidade (±20%) e turnover no objetivo de treino.
- Orçamentos iguais Optuna vs aleatório; sem herança de fitness.
- Não se promove estratégia com OOS não positivo ou não sobrevivente a custos caros.
