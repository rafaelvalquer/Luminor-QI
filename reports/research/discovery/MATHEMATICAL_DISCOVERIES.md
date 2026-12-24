# MATHEMATICAL_DISCOVERIES.md — Luminor QI V6.1

> Descobertas matemáticas e correções aplicadas (ETAPA 1 — Auditoria matemática).

## Correção 1 — Programação genética: cruzar_arvores (core/research/programacao_genetica.py)

Problema: a função apenas copiava os indivíduos pais (deep copy), sem troca de material genético.
Correção: implementada troca real de subárvores (subtree crossover) com:
- Seleção aleatória de nó em cada pai
- Troca de subárvores entre pais
- Controle de profundidade máxima (max_prof) para evitar explosão de complexidade
- Mutação de constantes (+/- 0.5 com taxa 0.3)
- Simplificação: subárvores com complexidade > 30 são substituídas por árvore aleatória rasa
Teste: tests/test_programacao_genetica.py::test_cruzar_arvores_mistura (comprova que filhos diferem dos pais e são avaliáveis).

## Correção 2 — Programação genética: retorno da árvore (pesquisa_genetica)

Adicionado `melhor_arvore` (deep copy) ao dicionário de retorno, permitindo reutilização da expressão descoberta fora do treino sem reconstrução a partir de string.

## Descobertas matemáticas (dados reais)

- Nenhuma das 15 famílias apresentou correlação preditiva significativa fora da amostra.
- GP (QDL-D) encontrou correlações de treino entre 0.04 e 0.10 (irrelevantes para predição).
- Expressões descobertas pelo GP: formas triviais (`ret`, `vol`, `abs((-0.093 min ret))`, `log(ret)`).
- Nenhuma nova fórmula com poder preditivo fora da amostra foi identificada.

## Dados e integridade (ETAPA 1 — item 3.1)

Identificada contaminação por eventos corporativos não ajustados em retornos extremos:
- PETR4: desdobramentos 2000-06-23 (515→51.51) e 2005-09-01 (130→32.3)
- SAPR4: 2020-03-30 (14.3→4.94)
- PSSA3: 2008-03-31 (53.2→17.8)
O módulo core/corporate_actions existe (engine + modelos) mas opera como stub (origem="stub", eventos em memória). Ajuste forward/backward de preços por desdobramento/grupamento/bonificação/provento está implementado na engine, mas não está aplicado no pipeline de carga de dados (carregar_candles usa séries brutas do COTAHIST curado).
Recomendação: registrar eventos corporativos por ativo, aplicar ajuste point-in-time e separar séries brutas / ajustadas / quarentena. Não eliminar observações extremas legítimas.
