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

### QDL-H — Novas hipóteses derivadas do conhecimento acumulado (H-26 a H-28)
- H-26 (momentum + volume relativo): 0 retornos (sem sinal acionado), Sharpe 0.
- H-27 (momentum ajustado por assimetria): 2020 +0.0160, mas Sharpe -0.01; não passa filtro.
- H-28 (reversão com limiar de z adaptativo): retorno negativo (Sharpe -0.84) em todos os períodos.
- 0 hipóteses PROMISSORA; nenhuma sobrevive ao filtro de seletividade.

### QDL-F — Inteligência adaptativa (AdaptiveStrategyEngine, 4 ativos, 3 períodos)
- Nenhuma versão adaptativa supera consistentemente as componentes ou o B&H.
- Filtros conservadores (adapt_02/03) geram 0 operações; adapt_01 (3 componentes) negativo na maioria dos períodos.

### QDL-G — Portfólio igual-peso de 4 componentes (5 ativos)
- 2008-2009: perde menos que B&H médio (-0.0070 vs -0.1405), mas ambos negativos.
- 2020: +0.0072 vs B&H +0.2470 (abaixo); 2025-2026: -0.0233 vs -0.0065 (abaixo).
- Sem edge reproduzível; diversificação só reduz perda em crise.

### QDL-R — Robustez e sensibilidade (5 ativos, 3+ períodos)
- Custos elevados (0.5%+): nenhuma estratégia fica positiva; a maioria vira negativa/fragil.
- Sensibilidade a parâmetros: resultados estáveis em torno de zero, sem limiar positivo robusto.
- Walk-forward (treino 2010-2014 → teste): treino negativo para todas; teste apenas adaptativo ~0.0007.
- Nenhuma estratégia é robusta; não há o que robustecer.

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

Não há estratégias homologadas. Conforme as regras de execução, não se reduziram critérios científicos. Os resultados negativos estão preservados. Próximo passo: formular novas hipóteses (QDL-H) e testes de robustez (QDL-R), possivelmente focando em (a) pares com preço de ambos os ativos no motor multi-ativo, (b) períodos de crise específicos, (c) combinações de sinais com filtros mais seletivos, (d) dados de volume de verdade (hoje proxy via volatilidade) e dados multi-ativo para spreads.

## Status da busca (ETAPA 3/4/6 — itens 4, 5, 11-16)

- Hipóteses automáticas (QDL-C, H-17..H-25): testadas, 0 promissoras.
- Hipóteses novas (QDL-H, H-26..H-28): testadas, 0 promissoras.
- Inteligência adaptativa (QDL-F): testada, sem edge.
- Portfólio (QDL-G): testado, sem edge.
- Robustez/sensibilidade/walk-forward (QDL-R): testado, nenhuma estratégia robusta.

Resultado global após QDL-A..R: 0 estratégias homologadas, 0 edge reproduzível em 6 períodos e 20+ ativos. A ausência de edge é o resultado científico consolidado.
