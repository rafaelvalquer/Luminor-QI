# GENERATION_EVOLUTION.md — Luminor QI V6.1

> Evolução por gerações científicas (ETAPA 5 — Pesquisa em gerações).
> Cada geração comparada com a anterior; valor incremental registrado ou ausência de melhoria explicitada.

| Geração | Abordagem | Implementado | Testado | Resultado | Valor incremental vs anterior |
|---------|-----------|--------------|---------|-----------|-------------------------------|
| G1 | Modelos matemáticos simples interpretáveis (reversão, momentum, equilíbrio dinâmico) | Sim (15 famílias) | Sim (QDL-A, QDL-B) | Nenhum edge fora da amostra | N/A (linha de base) |
| G2 | Otimização de parâmetros e horizontes (conservadores) | Sim (PARAMS_DEFAULT) | Sim (QDL-A, QDL-B) | Sem melhora | Nenhum |
| G3 | Combinação de variáveis e indicadores (z, vol, mom, regime) | Sim | Sim | Sem melhora | Nenhum |
| G4 | Especialização por contexto (regime, setor, horizonte) | Parcial (V6-EXP-08, 10) | Sim (QDL-B) | Sem melhora | Nenhum |
| G5 | Expressões matemáticas descobertas automaticamente (GP) | Sim (programacao_genetica corrigida) | Sim (QDL-D) | Correlação treino 0.04-0.10; não generaliza | Nenhum |
| G6 | Estratégias híbridas (Kalman+reversão, GARCH+momentum) | Sim (V6-EXP-14) | Sim (QDL-A, QDL-B) | Sem melhora | Nenhum |
| G7 | Seleção adaptativa (não operar, confiança) | Sim (V6-EXP-15, AdaptiveStrategyEngine) | Sim (QDL-A, QDL-B) | Sem melhora | Nenhum |
| G8 | Portfólio de estratégias | Não executado | — | — | N/A (sem estratégia individual com edge) |

## Comparação entre gerações

Não houve valor incremental entre gerações. Todas convergiram para a mesma conclusão: não há edge estatístico reproduzível nos dados e períodos testados com as abordagens implementadas.

## Decisão

Não avançar para gerações seguintes com as mesmas abordagens sem uma nova hipótese fundamentada. Próximo passo (QDL-H): formular novas hipóteses derivadas do conhecimento acumulado, possivelmente com foco em pares (multi-ativo), períodos de crise ou filtros de seletividade mais rigorosos.
