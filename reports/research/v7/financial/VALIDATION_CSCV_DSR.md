# VALIDATION_CSCV_DSR.md — Validacao robusta (ETAPA 18)

Dados: preco bruto (sem proventos/eventos) — limitacao registrada.

- Estrategias (N=4): ['momentum_60', 'sma_20_60', 'reversao_20', 'mom_risco_60']
- Melhor por Sharpe: reversao_20 (Sharpe 0.17)
- DSR: sharpe_anual=0.17, esperanca_max(N testadas)=0.03, DSR_prob=0.2612 (skew=-1.54, kurt=25.06)
- CSCV: combinacoes=252, PBO=0.869, logit_medio=-3.829
- Stationary bootstrap Sharpe IC95: [-0.12, 0.50]
- Sobrevive (DSR>0 e PBO<0.5)? False

Leitura: DSR penaliza por nº de tentativas; PBO/CSCV estima overfit; IC bootstrap incide incerteza do Sharpe. Todos com dados de preco bruto.
