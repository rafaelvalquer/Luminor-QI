# HYPOTHESIS_REGISTRY.md — Luminor QI V6.1

> Registro de hipóteses científicas formuladas e testadas (ETAPA 7 — Memória Científica).
> Cada hipótese é falsificável; resultados positivos e negativos são registrados.

## Hipóteses testadas (Campanhas QDL-A, QDL-B, QDL-C, QDL-D)

| ID | Hipótese | Família | Ativos | Período | Resultado | Edge reproduzível? |
|----|----------|---------|--------|---------|-----------|---------------------|
| H-01 | Desvio extremo (z-score robusto) condicionado a vol/volume prediz reversão | V6-EXP-01 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero; não supera B&H | Não |
| H-02 | Momentum ajustado por volatilidade (vol targeting) gera retorno positivo | V6-EXP-02 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero; não supera B&H | Não |
| H-03 | Reversão só quando VR móvel < limiar e autocorrelação negativa | V6-EXP-03 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-04 | Desvio vs equilíbrio dinâmico (Kalman) prediz reversão à média | V6-EXP-04 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-05 | OU half-life curto + desvio prediz recuperação com probabilidade | V6-EXP-05 | 20 | 2015-2018, 2023-2024 | Quase sempre 0 ops (sem sinal) | Não |
| H-06 | P(retorno futuro positivo | contexto: tendência, vol, desvio) > margem | V6-EXP-06 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-07 | Spread de pares com z-score + half-life prediz reversão relativa | V6-EXP-07 | 20 | 2015-2018, 2023-2024 | 0 ops (sem par de preço informado) | Não |
| H-08 | Força relativa vs setor prediz desempenho futuro | V6-EXP-08 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero; não supera B&H | Não |
| H-09 | Volatilidade dinâmica (EWMA/GK) adapta entrada e exposição | V6-EXP-09 | 20 | 2015-2018, 2023-2024 | 0 ops na maioria | Não |
| H-10 | Clusters de regime (K-means retorno/vol) geram sinais distintos | V6-EXP-10 | 20 | 2015-2018, 2023-2024 | Alto turnover, retorno negativo, Sharpe muito baixo | Não |
| H-11 | Regressão logística prediz direção do próximo retorno | V6-EXP-11 | 20 | 2015-2018, 2023-2024 | 0 ops (sem sinal acima do limiar) | Não |
| H-12 | Expressão simbólica linear (ret, vol, z) prediz retorno | V6-EXP-13 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-13 | Híbrido Kalman + reversão com filtro de volatilidade | V6-EXP-14 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-14 | Híbrido GARCH proxy + momentum com vol controlada | V6-EXP-14 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-15 | Não operar quando confiança baixa ou vol alta preserva capital | V6-EXP-15 | 20 | 2015-2018, 2023-2024 | Retorno negativo ou zero | Não |
| H-16 | Programação genética descobre expressão preditiva de retorno t+1 | QDL-D (GP) | 8 | treino 2010-2014 / teste 2015-2018 | Correlação treino baixíssima (0.04-0.10); não generaliza | Não |
| H-17 | Queda extrema (z < -z_entrada) com vol decrescente prediz reversão de alta | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade (Sharpe, ops, margem) | Não |
| H-18 | Alta extrema (z > z_entrada) com vol decrescente prediz reversão de baixa | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-19 | Momento curto e longo alinhados com vol < limiar → continuação | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-20 | Divergência setorial negativa → reversão para o setor | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | 0 ops (sem sinal acionado) | Não |
| H-21 | Redução de volatilidade + desvio → breakout na direção do desvio | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-22 | z-score extremo (1.5) + vol controlada → reversão condicional | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-23 | z-score extremo (2.0) + vol controlada → reversão condicional | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-24 | z-score extremo (2.5) + vol controlada → reversão condicional | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Vence B&H em alguns períodos mas não passa filtro de seletividade | Não |
| H-25 | OU half-life curto (< 30) + |z| > 2 → reversão na direção da média | QDL-C (nova) | 6 | 2008-2009, 2020, 2025-2026 | Quase sempre 0 ops ou retorno negativo; não passa filtro | Não |

## Regras do registro

- Hipóteses repetidas não são reexecutadas sem justificativa científica.
- Todas as hipóteses acima foram testadas com dados reais, motor MotorExecucao, custos e slippage reais.
- Nenhuma hipótese atingiu critério de homologação (edge estatístico fora da amostra + robustez).
