# CAMP_FBC_20_ATIVOS.md — Generalização/regimes (ETAPA 36)

Painel: 20 ativos, 2230 datas (2018-2026). Preco bruto (sem proventos/eventos). Regimes PIT (vol trailing 60 / Meta Selic trailing medianas). V7.2: estrategias causais (lag=1, execucao T+1, sem look-ahead); curva global integral com custos/caixa/reconciliacao. Resultados antigos (ex. +927%) sao INVALIDOS para homeologacao (preservados).

| estrategia | regime_crit | regime | n | acc | alfa_anual | beta | metodologia |
|---|---|---|---|---|---|---|---|
| momentum_60 | global | todos | 2230 | +0.1559 | -0.0049 | 0.40 | causal_lag1_sem_custos |
| sma_20_60 | global | todos | 2230 | +0.1086 | -0.0103 | 0.41 | causal_lag1_sem_custos |
| momentum_60 | global_integral | todos | 2230 | -0.9840 | -0.4875 | 0.40 | integral_causal_custos_caixa_reconciliado |
| momentum_60 | selic_regime | selic_alta | 1323 | +0.1083 | -0.0097 | 0.54 | causal_lag1_sem_custos |
| momentum_60 | selic_regime | selic_baixa | 907 | +0.0430 | -0.0051 | 0.31 | causal_lag1_sem_custos |
| sma_20_60 | selic_regime | selic_alta | 1323 | +0.0079 | -0.0272 | 0.53 | causal_lag1_sem_custos |
| sma_20_60 | selic_regime | selic_baixa | 907 | +0.0999 | +0.0082 | 0.33 | causal_lag1_sem_custos |
| momentum_60 | vol_regime | vol_alta | 604 | -0.2825 | -0.0890 | 0.31 | causal_lag1_sem_custos |
| momentum_60 | vol_regime | vol_baixa | 1626 | +0.6110 | +0.0061 | 0.51 | causal_lag1_sem_custos |
| sma_20_60 | vol_regime | vol_alta | 604 | -0.2020 | -0.0404 | 0.34 | causal_lag1_sem_custos |
| sma_20_60 | vol_regime | vol_baixa | 1626 | +0.3893 | -0.0149 | 0.50 | causal_lag1_sem_custos |

Leitura: regimes PIT (sem futuro). Indicar estrategias com alfa positivo de forma consistente por regime; nao homologar por um unico regime.
