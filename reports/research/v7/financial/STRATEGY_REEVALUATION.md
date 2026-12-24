# STRATEGY_REEVALUATION.md — CAMP-FBB (ETAPA 22/35)

Dados: preco bruto COTAHIST (sem proventos/eventos corretidos — DATA_INTEGRITY.md). Caixa: Meta Selic (432) como referencia, NAO e rendimento recebido. Custo nova = 20bps/troca. ANTIGA = sem custos/sem caixa.

| estrategia | nova_acc | antiga_acc | nova_sharpe | antiga_sharpe | nova_mdd | alfa_anual | beta | exp_media | fora |
|---|---|---|---|---|---|---|---|---|
| sma_20_60 | +0.2208 | -0.0814 | 0.44 | -0.12 | -0.1398 | +0.0372 | -0.00 | 0.49 | 0.10 |
| momentum_60 | +2.9584 | +2.1539 | 2.56 | 2.13 | -0.0736 | +0.2371 | -0.00 | 0.52 | 0.10 |
| reversao_20 | -0.7495 | -0.7944 | -2.34 | -2.71 | -0.7546 | -0.2306 | -0.00 | 0.49 | 0.11 |
| mom_risco_60 | +2.9462 | +2.1431 | 2.55 | 2.13 | -0.0736 | +0.2366 | -0.00 | 0.52 | 0.10 |

Diferencas nova-velha devem ser explicadas por custos, remuneracao de caixa, exposicao/temporada-fora e metricas de risco/alfa.
