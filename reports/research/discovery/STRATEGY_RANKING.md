# STRATEGY_RANKING.md — Luminor QI V6.1

> Rankings separados por critério (ETAPA 7 — Ranking Inteligente).
> Nenhum ranking baseado exclusivamente no maior retorno. Nenhuma estratégia homologada.

## Ranking por retorno líquido (teste final, todos períodos)

Todas as estratégias apresentaram retorno líquido <= Buy and Hold em períodos de tendência de alta, e retorno negativo (ou zero) em períodos de queda. Não há estratégia com retorno positivo consistente e reproduzível.

| Posição | Estratégia | Melhor retorno observado | Ativo | Período | Nota |
|---------|-----------|-------------------------|-------|---------|------|
| 1 | v6_exp_02_momentum_risco | +0.0414 | PETR4 | 2015-2018 | Abaixo de B&H (+0.4104) |
| 2 | v6_exp_08_forca_relativa_setorial | +0.0431 | EMBR3 | 2023-2024 | Abaixo de B&H (+0.5117) |
| 3 | v6_exp_05_processo_estocastico | +0.0186 | SBSP3 | 2023-2024 | 2 ops, abaixo de B&H |
| 4 | v6_exp_15_adaptativo_nao_operar | +0.0260 | WEGE3 | 2023-2024 | Abaixo de B&H (+0.3803) |
| ... | (demais) | <= 0.03 | varios | varios | Negativo ou zero |

## Ranking por retorno ajustado ao risco (Sharpe)

Todas as estratégias com operações apresentaram Sharpe negativo ou próximo de zero. Não há estratégia com Sharpe > 1 consistente.

## Ranking por robustez

Nenhuma estratégia apresentou robustez (estabilidade entre períodos e ativos). O melhor resultado de um ativo não se repetiu em outro.

## Estratégias complementares

Não há estratégias com retorno individual elevado que justifiquem combinação. Todas as famílias são classificadas como DESCARTADA (sem evidência de vantagem).

## Classificação científica (ETAPA 6)

| Família | Classificação |
|---------|---------------|
| V6-EXP-01 a V6-EXP-15 | DESCARTADA |
| QDL-D (programação genética) | DESCARTADA |
| Homologadas | 0 |
