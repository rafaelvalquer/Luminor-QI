# V7_CONSOLIDATED_REPORT.md — Relatório consolidado V7

> Data: 2026-12-24. IMPLEMENTADO ≠ TESTADO ≠ VALIDADO ≠ HOMOLOGADO.

## 1. Fase 0 (V6.2) — CONCLUÍDA
Correções 3.1–3.4 documentadas em `reports/research/v62/V7_FASE0_CORRECOES.md`;
suíte 644 passed / 4 PostgreSQL esperadas. Sem bônus de operações; NSGA-II real;
composto não sobreposto; guard de amostra.

## 2. Fase 1 — Fundamental Data Engine
- IMPLEMENTADO: schema (`core/fundamental/models.py`), PIT engine
  (`core/fundamental/pit_store.py`, reusa `PointInTimeManager` STRICT), indicadores
  setor-aware, testes adversariais (divulgação futura não altera passado;
  reapresentação preservada; sem procedência → quarentena).
- BLOQUEADO: coleta CVM (endpoints 404/não confirmados). Sem dados reais.
  Campanhas CAMP-A e fundamentais de CAMP-B: PENDENTES.

## 3. Fase 2 — Macro Engine
- IMPLEMENTADO: cliente BCB SGS chunked/por ano (`core/macro/client.py`) com cache,
  limitação de vintages; regimes causais HMM (`core/macro/regimes.py`), causal
  (testado). Dados reais acessíveis (Selic/CDI 2015–2026).

## 4. Fases 3/4 — Fatores e Factor Discovery (CAMP-B)
- Fatores de PREÇO (momentum/low-vol) e MACRO (Selic nível/vol, P(recessão)) com
  dados reais (COTAHIST + BCB). Fundamentais: pendentes (CVM).
- RESULTADO CAMP-B (`reports/research/v7/FACTOR_RANKING.md`): 241 IC records.
  Price factors: `momentum_20` IC −0,031 (n=60), `momentum_126` −0,043 (n=60),
  `low_vol_20` −0,015 (n=60), `vol_60` −0,039 (n=60) → todas DESCARTADA
  (IC negativo). Macro `macro_selic_nivel`: IC +0,012 (n=1, temporal) →
  EXPLORATÓRIA (negligenciável). Nenhum fator PROMISSORA.
- Limitação: n por célula/inferência formal e interações/ablação pendentes.
  Fundamentais: PENDENTE_BLOQUEIO (CVM 404); motor/schema/PIT/indicadores
  implementados e testados.

## 5. Fases 5-11
- Estratégias V7-EXP, ML/GP V7, adaptativa, portfólio, otimização ampliada:
  pendentes de dados/fatores e infraestrutura. Execução progressiva após validação.

## 6. Classificação / homologação
- Nenhuma estratégia/fator HOMOLOGADO ou PROMISSORA consolidado em V7.
- Resultados negativos/bloqueios preservados (`NEGATIVE_RESULTS.md`,
  `HYPOTHESIS_REGISTRY.md`, `MATHEMATICAL_DISCOVERIES.md`, `DATA_COVERAGE.md`).

## 7. Reprodutibilidade / próximos passos
- Scripts: `scripts/campanha_v7_campb.py`; testes `test_fundamental_pit.py`,
  `test_macro_regimes.py`; suíte completa.
- Próximos: (a) validar/obtiver CVM (se permitido) → CAMP-A e fundamentais;
  (b) inferência formal + interações/ablação; (c) integrar fatores ao
  MotorExecucao; (d) macro/portfólio/ML/GP conforme fases.
