# CAMP_FBC_20_ATIVOS.md — Generalização/regimes (ETAPA 36)

Painel: 20 ativos, 2230 datas (2018-2026). Preco bruto (sem proventos/eventos). Regimes PIT (vol trailing 60 / Meta Selic trailing medianas). Caixa/referencia: Meta Selic (proxy).

| estrategia | regime_crit | regime | n | acc | alfa_anual | beta |
|---|---|---|---|---|---|---|
| momentum_60 | global | todos | 2230 | +9.2751 | +0.2443 | 0.35 |
| sma_20_60 | global | todos | 2230 | +0.3064 | +0.0087 | 0.40 |
| momentum_60 | selic_regime | selic_alta | 1308 | +3.0003 | +0.2454 | 0.47 |
| momentum_60 | selic_regime | selic_baixa | 922 | +1.5686 | +0.2393 | 0.29 |
| sma_20_60 | selic_regime | selic_alta | 1308 | +0.0576 | -0.0132 | 0.53 |
| sma_20_60 | selic_regime | selic_baixa | 922 | +0.2353 | +0.0361 | 0.32 |
| momentum_60 | vol_regime | vol_alta | 604 | +0.6491 | +0.2461 | 0.24 |
| momentum_60 | vol_regime | vol_baixa | 1626 | +5.2306 | +0.2156 | 0.51 |
| sma_20_60 | vol_regime | vol_alta | 604 | -0.1571 | -0.0198 | 0.33 |
| sma_20_60 | vol_regime | vol_baixa | 1626 | +0.5499 | +0.0020 | 0.50 |

Leitura: regimes PIT (sem futuro). Indicar estrategias com alfa positivo de forma consistente por regime; nao homologar por um unico regime.
