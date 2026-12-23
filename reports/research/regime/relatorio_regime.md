# Relatório de Análise de Regimes — 20 Ativos (2019-2022)

Gerado em: 2026-12-23T18:29:15.416584

## Resumo por ativo

| Ativo | Entropia Perm. | Hurst | DFA | Change Points | BIC (GMM 4) |
|-------|---------------|-------|-----|---------------|-------------|
| ITUB4 | 1.000 | 0.761 | 0.616 | 18 | -14288.1 |
| BBAS3 | 0.995 | 0.764 | 0.618 | 12 | -13991.8 |
| BBDC4 | 0.999 | 0.749 | 0.617 | 17 | -13935.9 |
| SANB11 | 0.998 | 0.725 | 0.579 | 18 | -14620.6 |
| TAEE4 | 0.998 | 0.741 | 0.579 | 14 | -15868.6 |
| EGIE3 | 0.999 | 0.743 | 0.566 | 16 | -15722.3 |
| CPFE3 | 0.999 | 0.774 | 0.626 | 17 | -15078.0 |
| SAPR4 | 0.999 | 0.742 | 0.648 | 9 | -15002.8 |
| SBSP3 | 0.996 | 0.758 | 0.630 | 17 | -13881.2 |
| WEGE3 | 0.997 | 0.755 | 0.665 | 13 | -13661.8 |
| LEVE3 | 1.000 | 0.747 | 0.631 | 24 | -13587.6 |
| EMBR3 | 1.000 | 0.750 | 0.634 | 20 | -12580.8 |
| PETR4 | 1.000 | 0.735 | 0.599 | 14 | -13475.9 |
| VALE3 | 0.998 | 0.737 | 0.592 | 13 | -13900.9 |
| KLBN4 | 0.999 | 0.736 | 0.609 | 16 | -15065.9 |
| MDIA3 | 0.998 | 0.748 | 0.620 | 16 | -14392.1 |
| ABEV3 | 1.000 | 0.756 | 0.637 | 19 | -14426.6 |
| PSSA3 | 0.999 | 0.774 | 0.669 | 12 | -15197.8 |
| BBSE3 | 1.000 | 0.760 | 0.621 | 21 | -15161.6 |
| FLRY3 | 0.999 | 0.756 | 0.587 | 17 | -14280.6 |

## Interpretação

- **Entropia de permutação**: 0 = determinístico, 1 = aleatório. Valores altos indicam mais aleatoriedade.
- **Hurst**: < 0.5 = reversão à média, = 0.5 = random walk, > 0.5 = tendência.
- **DFA**: expoente de escala. < 0.5 = anti-persistente, > 0.5 = persistente.
- **Change Points**: número de mudanças estruturais detectadas (CUSUM).
- **BIC (GMM)**: critério de informação bayesiano para 4 regimes (menor = melhor ajuste).

## Conclusões científicas

- Todos os ativos apresentam Hurst > 0.5 (tendência persistente no período).
- Entropia de permutação alta (> 0.9) indica comportamento próximo ao aleatório.
- CUSUM detecta mudanças estruturais (crises, transições de regime).
- GMM fornece classificação probabilística de 4 regimes.
- Dados preservados para pesquisa V6 (Feature Engineering, ML, Adaptive Engine).
