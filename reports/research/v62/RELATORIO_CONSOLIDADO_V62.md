# RELATORIO_CONSOLIDADO_V62.md — Luminor QI V6.2

> Relatório consolidado da V6.2 (engenharia científica e integridade de dados).
> Data: 2026-12-24. Motor: 5.1.0. Commits: ver `git log`.

## 1. Objetivo e escopo

Auditar/corrigir a confiabilidade dos experimentos (dados, motor, estatística,
validação temporal), reexecutar campanhas e identificar evidências reais de
vantagem operacional — sem reduzir critérios e sem inventar resultados.

## 2. O que foi corrigido (com evidência)

- **Dados/volume:** volume financeiro = `voltot` (antes `preofv`, preço de
  oferta); PN incluído (PETR4/SAPR4); `faccot` não usado como lote (agora
  `fator_cotacao`). Testes e relatório: `DATA_INTEGRITY_REPORT.md`.
- **Eventos corporativos:** desdobramentos/grupamentos detectados e ajustados
  retroativamente (PETR4 10/4/2, BBAS3 3/2, VALE3 3/2, WEGE3 2/2, LEVE3 3,
  BBDC4 10/3/2/2, SAPR4 3, PSSA3 3/2); quarentena para ilíquidos (WEGE3 2007).
  Efeito: falsos −50%/−66%/−90% eliminados (ex.: WEGE3 B&H 2010–2026 1,56→9,25).
- **Motor:** sem alavancagem, caixa não negativo, execução em abertura, stop/alvo
  com motivo/gap, liquidação no fechamento, exposição/turnover. Cenários de
  conhecimento aprovados (100@20→100@22 = +200; stop −150; alvo +200). Relatório:
  `FINANCIAL_ENGINE_AUDIT.md`.
- **Estatística:** p-valores JB/SW/LB conferem com scipy/statsmodels; ADF diverge
  em regime/quebra (limitação); Hurst R/S viesado → Hurst agregado/VR/DFA;
  Holm/BH implementados e testados. Relatório: `STATISTICAL_AUDIT.md`.
- **Validação temporal:** expanding/rolling + embargo, janelas 60/126/252/504;
  180 configs, **0 com OOS>0**, **0 sobrevivendo a custos caros**; composição
  calculada **só sobre janelas não sobrepostas** (sobreposição sinalizada e
  excluída da composição). Ver `validacao_temporal/` e `V7_FASE0_CORRECOES.md`.
- **Otimização (após validação):** Optuna TPE vs aleatório, 25 trials, seleção
  só no treino, OOS único, penalidade de sensibilidade ±20% (clampada) e
  turnover. Momentum_risco melhorou OOS vs default (ITUB4 −0,107→−0,053;
  PETR4 −0,133→−0,046) mas permanece negativo e não sobrevive a custos caros.
  reversao_adaptativa converteu para 0 trades OOS (sem atividade). Ver `otimizacao/`.
- **Otimização comparativa (20 trials/arm):** Optuna vs NSGA-II (real:
  não-dominado + crowding) vs GA vs aleatório, **sem bônus por operações**,
  **filtro de elegibilidade** (≥5 trades), perturbação clampada, confirmação
  aninhada, guard de amostra (≥20 trades) p/ PROMISSORA. momentum_risco:
  todos DESCARTADA (negativos/sem sobrevivência). reversao_adaptativa: arms
  degeneram para 0 trades (SEM OPERAÇÕES) ou random com 13 trades OOS +0,026
 /sobrevive → INCONCLUSIVA (amostra < 20). Nenhuma PROMISSORA. Ver
  `otimizacao_comparativa/` e `V7_FASE0_CORRECOES.md`.
- **Reexecução QDL-D/E/F/G (50 registros):** QDL-D-GP 23 DESCARTADA (correlação
  treino ~0,04); QDL-E híbridos com ablação; QDL-F adaptativo/ensemble/H-26
  volume; QDL-G portfólio vs B&H. 35 DESCARTADA e 15 EXPLORATÓRIA (positivos
  de período único, não robustos). Ver `qdl_def_q62/`.

## 3. Reexecução QDL-V6.2 (10 ativos × 3 períodos)

432 execuções com dados ajustados e motor corrigido: **0 PROMISSORA, 0
HOMOLOGADA**; 282 DESCARTADA, 66 INCONCLUSIVA (07/08 sem par/setor), 55 SEM
OPERAÇÕES, 29 EXPLORATÓRIA. H-26 com volume real: DESCARTADA. Ver
`EXPERIMENT_REVALIDATION.md`, `STRATEGY_RESULTS.md`, `qdl_v62/`.

## 4. Validação adversarial e múltiplas hipóteses

- Look-ahead: testes aprovados (alterar futuro não altera passado) em motor,
  funções causais e walk-forward (`test_v62_lookahead.py`,
  `test_v62_temporal.py`).
- Múltiplas hipóteses: Holm/BH conferem com statsmodels; universo = todas as
  execuções (não só vencedores) (`test_v62_multiplas.py`).

## 5. Critérios de conclusão (item 22)

- [x] Eventos corporativos tratados/isolados; [x] volume correto; [x] motor
  reconciliado; [x] B&H via motor; [x] custos documentados (3 cenários);
  [x] métricas validadas (com limitações documentadas); [x] testes adversariais;
  [x] campanhas classificadas e válidas reexecutadas; [x] reprodutibilidade
  (scripts/hashes/commit); [x] relatório científico publicado.
- **0 homologações** — resultado honesto; ausência de edge não é falha das
  hipóteses anteriores (dados/implementação corrigidos).

## 6. Suporte de testes

630 passed, 4 falhas PostgreSQL esperadas (servidor desligado). Suíte completa
em `pytest -q`.

## 7. Limitações / impedimentos reais

- Proventos e CDI/Ibovespa não estão na base → séries de preço; referências
  macro não disponíveis (não inventadas).
- Parquet curado ausente (fallback CSV); linha malformada BCBR20 registrada.
- Sem fonte externa offline; eventos inferidos do COTAHIST (origem documentada).
- Otimização limitada a 25 trials e 2 estratégias/2 ativos por custo computacional.

## 8. Próxima geração (proposta)

1. Ingestão de proventos/CDI/Ibovespa e motor multi-ativo (pares/spreads) com
   volume real.
2. Reexecução e otimização (orçamentos maiores, regiões robustas) com esses dados.
3. Novos períodos independentes quando disponíveis; validação nested temporal.
4. Hipóteses com base teórica + testes adversariais antes de otimizar.
