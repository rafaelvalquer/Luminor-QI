# DISCOVERY_STATUS.md — Luminor QI V6.1

> Estado da descoberta quantitativa (ETAPA 8 — Relatórios e Evidências).
> Preserva resultados positivos e negativos. Não promove estratégias sem evidência.

## Resumo executivo

- Ferramentas V6 implementadas: 15 famílias experimentais (V6-EXP-01 a V6-EXP-15) integradas ao MotorExecucao (core/research/estrategias_v6.py).
- Programação genética corrigida: `cruzar_arvores` agora troca subárvores efetivamente (com teste de mistura genética dos pais).
- Campanhas executadas: QDL-A (5 ativos, 2015-2018), QDL-B (20 ativos, 2023-2024), QDL-D (8 ativos, GP, treino 2010-2014 / teste 2015-2018).
- Resultado geral: NENHUMA estratégia apresentou edge estatístico reproduzível fora da amostra. Buy and Hold dominou em períodos de tendência; em períodos de queda algumas estratégias perderam menos, mas todas com retorno negativo ou zero.
- Estratégias homologadas: 0.

## Métricas de progresso real

| Indicador | Valor |
|-----------|-------|
| Famílias matemáticas pesquisadas | 15 (V6-EXP-01..15) |
| Estratégias implementadas (causais, MotorExecucao) | 15 |
| Campanhas executadas | 3 (QDL-A, QDL-B, QDL-D) |
| Ativos pesquisados | 20 (universo completo) |
| Períodos pesquisados | 2015-2018, 2023-2024, 2010-2014(GP treino)/2015-2018(GP teste) |
| Candidatos únicos avaliados | ~600+ (5 estratégias x 15 famílias x 20 ativos) |
| Estratégias descartadas / sem edge | Todas as 15 famílias (nenhuma homologada) |
| Estratégias promissoras | 0 |
| Estratégias homologadas | 0 |
| Resultados negativos preservados | Sim (qdl-a, qdl-b, qdl-d) |

## Conclusão científica

Não foi identificada vantagem estatística reproduzível nas 15 famílias testadas. Conforme a regra de execução, não se reduziram critérios e não se forçou homologação. Os resultados negativos são preservados e documentados. Próximas hipóteses devem ser formuladas a partir desses resultados (ETAPA 6 / QDL-H).
