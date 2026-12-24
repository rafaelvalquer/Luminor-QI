# QDL_V62_STATUS.md — Luminor QI V6.2 (ETAPA 10)

> Status de execução autônoma da V6.2. Data: 2026-12-24.

## 1. Concluído

- ETAPA 1 (dados): auditoria de eventos corporativos e volume; correções
  (`voltot`, PN, `fator_cotacao`, ajuste retrospetivo, quarentena); integridade
  por ativo; hashes. Relatório: `DATA_INTEGRITY_REPORT.md`.
- ETAPA 2 (motor): auditoria + cenários de conhecimento; correções (sem
  alavancagem, caixa não negativo, execução em abertura, stop/alvo motivo/gap,
  liquidação no fechamento, exposição/turnover). Relatório:
  `FINANCIAL_ENGINE_AUDIT.md`.
- ETAPA 3 (B&H/refs): B&H via motor (100% exposição, sem stop/alvo); CDI/
  Ibovespa indisponíveis (formalizado); comparabilidade por exposição/turnover.
- ETAPA 4 (estatística): auditoria vs scipy/statsmodels (p-valores conferem);
  Hurst R/S viesado documentado (agregado/VR/DFA); Holm/BH implementados e
  testados vs statsmodels. Relatório: `STATISTICAL_AUDIT.md`.
- ETAPA 5 (reevaliação): QDL-V6.2 em 10 ativos × 3 períodos (432 execuções);
  classificação individual; 0 PROMISSORA/HOMOLOGADA. Relatório:
  `EXPERIMENT_REVALIDATION.md`, `STRATEGY_RESULTS.md`.
- ETAPA 6 (adversarial): testes de look-ahead (futuro não altera passado) aprovados;
  validação temporal (expanding/rolling + embargo, janelas 60/126/252/504) e
  **aninhada** (seleção no inner-train, teste externo, purga/embargo) implementadas
  e executadas: 180 configs simples, 0 com OOS>0, 0 sobrevivendo a custos caros
  (22-24 configs por estratégia batem B&H perdendo menos, mas todas OOS<0);
  nested com testes adversariais aprovados. Ver `validacao_temporal/`.
- ETAPA 7/18: otimização após validação em duas fases:
  (a) Optuna vs aleatório, 25 trials, penalidade de sensibilidade/turnover,
  OOS único (momentum_risco melhorou OOS vs default/controle, ainda negativo);
  (b) comparativa Optuna vs NSGA-II vs GA vs aleatório, 20 trials cada, com cap
  na penalidade de sensibilidade (−0,05) + bônus de atividade e confirmação
  aninhada: GA/Optuna melhores OOS em momentum_risco (−0,055/−0,049) vs default
  (−0,107/−0,133), todos negativos/sem sobrevivência; nested treino pode ser
  positivo (PETR4 +0,09/+0,12) com OOS negativo → overfitting/instabilidade;
  reversao_adaptativa degenera para 0 trades/score 0 (limitação documentada). Ver
  `otimizacao/` e `otimizacao_comparativa/`.
- Reexecução QDL-D/E/F/G no pipeline corrigido (50 registros): QDL-D-GP 23
  DESCARTADA (correlação treino ~0,04); QDL-E híbridos+ablação; QDL-F
  adaptativo/ensemble/H-26 volume; QDL-G portfólio vs B&H. 35 DESCARTADA,
  15 EXPLORATÓRIA (período único, não robusto). Ver `qdl_def_q62/`.
- ETAPA 9 (relatórios): os 7 arquivos obrigatórios + consolidado, temporal,
  otimização(s) e QDL-D/E/F/G em `reports/research/v62/`.

## 2. Critérios de conclusão (item 22) — checklist

- [x] Eventos corporativos tratados ou períodos afetados isolados (quarentena 2007 WEGE3).
- [x] Volume financeiro/negociado correto (`voltot`), sem preço de oferta.
- [x] Motor reconciliado (cenários de conhecimento; reconciliação).
- [x] Buy & Hold via MotorExecucao (não diferença de preços).
- [x] Custos documentados (3 cenários; assunções explícitas; sem reduzir para aprovar).
- [x] Métricas estatísticas validadas vs bibliotecas (com limitações de Hurst/ADF documentadas).
- [x] Testes adversariais de look-ahead aprovados.
- [x] Campanhas anteriores classificadas individualmente (revalidação).
- [x] Campanhas válidas reexecutadas (QDL-V6.2, 10 ativos).
- [x] Resultados reproduzíveis (scripts determinísticos; hashes/commit).
- [x] Relatório científico publicado (estes arquivos).

## 3. Impedimentos / limitações (reais, não inventados)

- Proventos (dividendos/JCP) não estão no CSV COTAHIST → séries de preço, sem total return; classificar como tal.
- CDI/Ibovespa/caixa não disponíveis na base → referências limitadas a B&H/controle.
- Parquet curado ausente (fallback CSV usado); linha malformada BCBR20 registrada.
- Sem fonte externa offline para validar eventos; detecção é inferida do COTAHIST (origem documentada).
- Otimização (Optuna/NSGA-II/GP) e ampliação de candidatos NÃO executadas nesta etapa, por respeito ao item 18 (só após validação) e item 2 (suspender novas famílias).

## 4. Próxima geração (proposta)

1. Ingestão de proventos/CDI/Ibovespa e motor multi-ativo (pares/spreads) com volume real.
2. Reexecução das estratégias com esses dados e novas hipóteses teóricas.
3. Otimização com orçamentos equivalentes e penalidade de sensibilidade, após nova validação.
4. Novos períodos independentes quando dados disponíveis.

## 5. Comunicação

- Commits/pushes: correções V6.2, auditorias, campanha e relatórios.
- Suprorte: 617 passed, 4 falhas PostgreSQL esperadas (servidor desligado).
