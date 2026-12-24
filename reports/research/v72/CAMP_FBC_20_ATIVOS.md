# CAMP_FBC_20_ATIVOS.md — Generalização/regimes (ETAPA 36)

Painel: 20 ativos, 2230 datas (2018-2026). Preco bruto (sem proventos/eventos). Regimes PIT (vol trailing 60 / Meta Selic trailing medianas). V7.2: estrategias causais (lag=1, execucao T+1, sem look-ahead); curva global integral com custos/caixa/reconciliacao. Resultados antigos (ex. +927%) sao INVALIDOS para homeologacao (preservados).

| estrategia | regime_crit | regime | n | acc | alfa_anual | beta | metodologia |
|---|---|---|---|---|---|---|---|
| momentum_60 | global | todos | 2230 | +0.1559 | -0.0049 | 0.40 | causal_lag1_sem_custos |
| sma_20_60 | global | todos | 2230 | +0.1086 | -0.0103 | 0.41 | causal_lag1_sem_custos |
| momentum_60 | global_integral | todos | 2230 | -0.9839 | -0.4870 | 0.40 | integral_causal_custos_caixa_reconciliado |
| momentum_60 | selic_regime | selic_alta | 1308 | +0.0739 | -0.0109 | 0.54 | causal_lag1_sem_custos |
| momentum_60 | selic_regime | selic_baixa | 922 | +0.0763 | -0.0006 | 0.31 | causal_lag1_sem_custos |
| sma_20_60 | selic_regime | selic_alta | 1308 | -0.0234 | -0.0286 | 0.53 | causal_lag1_sem_custos |
| sma_20_60 | selic_regime | selic_baixa | 922 | +0.1351 | +0.0122 | 0.33 | causal_lag1_sem_custos |
| momentum_60 | vol_regime | vol_alta | 604 | -0.2825 | -0.0890 | 0.31 | causal_lag1_sem_custos |
| momentum_60 | vol_regime | vol_baixa | 1626 | +0.6110 | +0.0061 | 0.51 | causal_lag1_sem_custos |
| sma_20_60 | vol_regime | vol_alta | 604 | -0.2020 | -0.0404 | 0.34 | causal_lag1_sem_custos |
| sma_20_60 | vol_regime | vol_baixa | 1626 | +0.3893 | -0.0149 | 0.50 | causal_lag1_sem_custos |

Leitura: regimes PIT (sem futuro). Indicar estrategias com alfa positivo de forma consistente por regime; nao homologar por um unico regime.

## V7.2 — Correcao causal e achado de contaminacao por eventos corporativos
- Estrategias agora causais (lag=1, execucao T+1): momentum_60 global +15.6% (alfa
  -0.5%/ano, beta 0.40); sma_20_60 +10.9% (alfa -1.0%/ano). Sem look-ahead.
- Curva INTEGRAL (momentum_60 + custos + caixa + reconciliacao): -98.4% acumulado.
  **Diagnostico:** o painel de 20 ativos em PRECO BRUTO contem saltos diarios
  extremos de EVENTO CORPORATIVO NAO AJUSTADO (SBSP3 -80%, SAPR4 -65%, WEGE3 -50%,
  BBAS3 -50% em dias isolados) -> contaminam o retorno e a carteira igualada. Nao
  sao perdas real da estrategia. Por isso o backtest 20-ativos bruto e
  **INCONCLUSIVO/INVALIDO para homeologacao financeira ate ha eventos corporativos
  legitimos** (bloqueio P3). detectar_possiveis_eventos sinaliza esses saltos
  (teste incluido). A correcao causal NAO corrige ausencia de ajuste/proventos.
- Anteriores +927% (V7.1) e +386% (FBB A) INVALIDOS (look-ahead e/ou contaminacao).
