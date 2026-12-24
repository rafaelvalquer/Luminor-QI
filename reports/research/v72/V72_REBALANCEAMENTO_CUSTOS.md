# V7.2 — Custos e turnover por frequencia de rebalanceamento

Estrategia: momentum_60 (long se pct_change(60)>0). Execucao causal (lag=1, backtest_causal), CDI (SGS 12), custos 0.2%/lado, slippage 0. Dados: preco bruto (sem proventos/eventos). Rebalanceamento: manter sinal entre rebalanceamentos (forward-fill).

| freq | dias | turnover/ano | custos_acum | acc | sharpe | mdd | alfa_anual | beta | expo_media | reconciliado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| diario | 1 | 262.8 | 1.1 | -0.9840 | -4.17 | -0.9842 | -0.4875 | 0.40 | 0.51 | True |
| semanal | 5 | 125.7 | 1.0 | -0.8383 | -1.72 | -0.8410 | -0.2274 | 0.42 | 0.51 | True |
| quinzenal | 10 | 90.1 | 1.0 | -0.6732 | -1.02 | -0.6868 | -0.1485 | 0.43 | 0.51 | True |
| mensal | 21 | 67.8 | 0.7 | -0.6129 | -0.72 | -0.6327 | -0.1344 | 0.54 | 0.53 | True |
