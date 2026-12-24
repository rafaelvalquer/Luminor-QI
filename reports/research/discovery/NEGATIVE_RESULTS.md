# NEGATIVE_RESULTS.md — Luminor QI V6.1

> Registro de resultados negativos e não-confirmados (ETAPA 8).
> Preservados para evitar repetição indefinida de experimentos rejeitados.

## Sumário dos resultados negativos

Nenhuma das 15 famílias experimentais V6 apresentou edge estatístico reproduzível fora da amostra em qualquer período testado.

### QDL-A — 5 ativos, 2015-2018
| Ativo | Buy & Hold | Melhor estratégia | Retorno melhor | Supera B&H? |
|-------|-----------|-------------------|----------------|-------------|
| ITUB4 | -0.2046 | v6_exp_01 (-0.0138) | -0.0138 | Sim (perde menos) |
| WEGE3 | -0.2357 | v6_exp_05 (-0.0055) | -0.0055 | Sim (perde menos) |
| PETR4 | +0.4104 | v6_exp_02 (+0.0414) | +0.0414 | Não |
| VALE3 | +0.5497 | v6_exp_03 (+0.0110) | +0.0110 | Não |
| EGIE3 | -0.1358 | v6_exp_03 (+0.0033) | +0.0033 | Sim (perde menos) |

Conclusão: em períodos de queda as estratégias perdem menos que B&H, mas todas com retorno negativo. Em períodos de alta (PETR4, VALE3) nenhuma supera B&H.

### QDL-B — 20 ativos, 2023-2024
- Buy & Hold variou de -0.3853 (MDIA3) a +0.5117 (EMBR3).
- Melhor estratégia por ativo variou entre -0.02 e +0.0431, sempre abaixo de B&H em ativos de tendência de alta.
- Sharpe das melhores estratégias: entre -3.00 e +2.00, quase sempre negativo ou insignificante.
- Muitas estratégias com 0 ops (não geraram sinal).

### QDL-D — Programação genética, 8 ativos, treino 2010-2014 / teste 2015-2018
- Correlação treino baixíssima (0.04-0.10) — sem sinal preditivo.
- Expressões descobertas: `abs((-0.093 min ret))`, `vol`, `ret`, `log(ret)`.
- Nenhuma expressão superou Buy and Hold fora da amostra (exceto quando B&H muito negativo).

### QDL-C — Novas hipóteses com filtro de seletividade, 6 ativos, 3 períodos (2008-2009, 2020, 2025-2026)
- 12 hipóteses geradas automaticamente (H-17 a H-25) testadas em 3 períodos independentes.
- 0 hipóteses passaram no filtro de seletividade (requer: Sharpe >= 0.5, ops >= 5, retorno > margem de segurança, consistência em >= 2 períodos).
- Resultado: 0 PROMISSORA, 66 EXPLORATORIA (vencem B&H em alguns períodos mas não passam no filtro rigoroso), 0 DESCARTADA.
- Nenhuma hipótese apresentou edge estatístico reproduzível em todos os períodos testados.

## Motivos de não homologação (por família)

| Família | Motivo principal |
|---------|-----------------|
| V6-EXP-01 | Retorno negativo, Sharpe negativo, não supera B&H em alta |
| V6-EXP-02 | Retorno negativo ou abaixo de B&H |
| V6-EXP-03 | Retorno negativo ou zero |
| V6-EXP-04 | Retorno negativo, Sharpe muito negativo |
| V6-EXP-05 | Quase sempre 0 ops (sinal não ativado) |
| V6-EXP-06 | Retorno negativo ou zero |
| V6-EXP-07 | 0 ops (preço de par não informado em estratégia individual) |
| V6-EXP-08 | Retorno negativo ou abaixo de B&H |
| V6-EXP-09 | 0 ops na maioria |
| V6-EXP-10 | Alto turnover, Sharpe muito negativo (-2 a -8) |
| V6-EXP-11 | 0 ops (predição não supera limiar) |
| V6-EXP-13 | Retorno negativo ou zero |
| V6-EXP-14 | Retorno negativo ou abaixo de B&H |
| V6-EXP-15 | Retorno negativo ou zero |
| QDL-D (GP) | Correlação treino irrelevante; não generaliza |

## Decisão

Não há estratégias homologadas. Conforme as regras de execução, não se reduziram critérios científicos. Os resultados negativos estão preservados. Próximo passo: formular novas hipóteses (QDL-H), possivelmente focando em (a) pares com preço de ambos os ativos no motor multi-ativo, (b) períodos de crise específicos, (c) combinações de sinais com filtros mais seletivos.
