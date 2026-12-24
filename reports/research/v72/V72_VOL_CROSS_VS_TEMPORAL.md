# V7.2 — Volatilidade combinada: selecao transversal vs sinal temporal

Fator: interacao vol_20 x vol_60. Abordagem A (temporal): long em todos quando vol_20*vol_60 >= mediana expanding. Abordagem B (cross-sectional): long nos top-K ativos por vol_20*vol_60 em cada data. Execucao causal (lag=1, backtest_causal), CDI (SGS 12), custos 0.2%. Dados: preco bruto (sem proventos/eventos).

| abordagem | expo_media | acc | sharpe | mdd | alfa_anual | beta | custos | reconciliado |
|---|---|---|---|---|---|---|---|---|---|
| temporal_mediana | 0.38 | -0.9002 | -1.68 | -0.9056 | -0.2918 | 0.63 | 1.2 | True |
| cross_sectional_top5 | 0.24 | -0.8613 | -2.88 | -0.8669 | -0.2409 | 0.31 | 1.3 | True |
| buy_and_hold | 1.00 | +0.5247 | 0.34 | -0.4057 | +0.0000 | 1.00 | 0.0 | True |
