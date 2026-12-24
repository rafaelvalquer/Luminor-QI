# SCIENTIFIC_APPROVAL.md — Luminor QI V6.2 (ETAPA 9)

> Estado de homologação científica. **Nenhuma estratégia homologada** nesta
> etapa. A infraestrutura V6.2 foi corrigida e validada; a ausência de edge é
> resultado honesto e não implica falha das hipóteses anteriores necessariamente
> (algumas podiam ser prejudicadas por dados/implementação, agora corrigidos).

## 1. Critérios de homologação (item 19) — status

| Critério | Status geral |
|----------|--------------|
| Retorno líquido positivo (consistente) | não atingido de forma reproduzível |
| Expectativa matemática positiva | não atingida de forma robusta |
| Amostra suficiente | atingida em muitos, mas sem sinal consistente |
| Robustez temporal | não atingida (varia por período) |
| Controle de risco | motor com stop/alvo/custos; estratégias não passam |
| Custos realistas | 3 cenários; sobrevivência a conservador não demonstrada |
| Evidência estatística | p-valores/VR/DFA auditados; sem sinal robusto |
| Estabilidade de parâmetros | sensibilidade (QDL-R) não mostra região robusta |
| Comparação válida com benchmarks | B&H via motor + exposição/turnover; não supera |

## 2. Classificação consolidada

- HOMOLOGADA: 0.
- PROMISSORA: 0.
- EXPLORATÓRIA: v6_exp_05 (média levemente positiva, 9/27) — sem promover.
- DESCARTADA: a maioria (retorno ≤ 0 ou ≤ B&H).
- SEM OPERAÇÕES: 55 execuções (não é neutro/Sharpe 0).
- INCONCLUSIVA: 07/08 (dados de par/setor ausentes) e casos com consistência
  insuficiente.
- INVÁLIDA: 0 após correções (motor reconciliado; testes adversariais).

## 3. O que foi corrigido que pode explicar resultados negativos anteriores

- Volume financeiro agora `voltot` (não `preofv`); PN incluído; `faccot` não
  usado como lote.
- Desdobramentos ajustados retroativamente (PETR4/BBAS3/VALE3/WEGE3/LEVE3/
  BBDC4/SAPR4/PSSA3), eliminando falsos −50%/−66%/−90%.
- Motor: execução em abertura, sem alavancagem, caixa não negativo, stop/alvo
  com motivo/gap, liquidação no fechamento, exposição/turnover.
- H-26 com volume real.
- Estatística: p-valores conferem com scipy/statsmodels; Hurst R/S viesado
  documentado (usar agregado/VR/DFA); correção multihipótese (Holm/BH).
- Look-ahead: testes adversariais aprovados (futuro não altera passado).

## 4. Decisão

Não homologar. Não reduzir critérios. Preservar resultados negativos. Próximos
passos propostos (após infraestrutura estável): (a) base de proventos/CDI/
Ibovespa; (b) dados de volume/negócio e motor multi-ativo para pares/spreads;
(c) otimização (Optuna/NSGA-II/GP) apenas com orçamentos equivalentes e
regiões robustas, após nova reexecução; (d) novas hipóteses com evidência
teórica e testes adversariais.

## 5. Reprodutibilidade

- Testes: `tests/test_v62_*.py` (motor, dados, look-ahead, múltiplas hipóteses,
  estimadores) + suíte completa (617 passed; 4 falhas PostgreSQL esperadas).
- Comits: correções V6.2 (dados/motor/ajustes) e campanha/revalidação.
- Hashes de dataset e versão do motor registrados.
