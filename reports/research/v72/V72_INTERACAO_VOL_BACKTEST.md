# V7.2 — Backtest fator interacao vol_20 x vol_60

Sinal: long quando (vol_20 * vol_60) >= mediana expanding (ambos altos), cash senao. Execucao causal (lag=1, backtest_causal), custos+slippage, caixa Meta Selic proxy. Dados: preco bruto (sem proventos/eventos).

| periodo | n_ativos | expo_media | est_acc | est_sharpe | est_alfa | est_beta | est_mdd | est_custos | bh_acc | bh_sharpe | reconciliado |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2008_2009 | 20 | 0.14 | -0.1136 | -0.33 | -0.0573 | 0.58 | -0.2215 | 0.2 | -0.0196 | 0.06 | True |
| 2020 | 20 | 0.03 | -0.0337 | -1.33 | -0.0345 | 0.00 | -0.0556 | 0.1 | -0.0874 | -0.05 | True |
| 2025_2026 | 20 | 0.41 | -0.4401 | -2.20 | -0.3318 | 0.62 | -0.4935 | 0.5 | +0.1143 | 0.41 | True |
| 2015_2026_global | 20 | 0.37 | -0.9261 | -1.48 | -0.2642 | 0.61 | -0.9333 | 1.5 | +1.2486 | 0.45 | True |
