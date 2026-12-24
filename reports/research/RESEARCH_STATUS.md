# RESEARCH_STATUS.md — Luminor QI

> Estado atualizado das campanhas de pesquisa quantitativa.
> Permite acompanhar a evolução diretamente pelo GitHub.
> Nao publicar grandes datasets brutos no repositorio.

## Universidade de pesquisa (20 ativos — todos validados)

| Setor | Ativo | Candles (2000-2026) | Status |
|-------|-------|---------------------|--------|
| Bancos | ITUB4 | 994 (2019-2022) / 4265 (2000-2026) | DISPONIVEL |
| Bancos | BBAS3 | 994 / 4265 | DISPONIVEL |
| Bancos | BBDC4 | 994 / 4265 | DISPONIVEL |
| Bancos | SANB11 | 4265 | DISPONIVEL |
| Energia | TAEE4 | 2325 | DISPONIVEL |
| Energia | EGIE3 | 2588 | DISPONIVEL |
| Energia | CPFE3 | 5507 | DISPONIVEL |
| Saneamento | SAPR4 | 6021 | DISPONIVEL |
| Saneamento | SBSP3 | 6686 | DISPONIVEL |
| Industria | WEGE3 | 994 / 3938 | DISPONIVEL |
| Industria | LEVE3 | 3938 | DISPONIVEL |
| Industria | EMBR3 | 6405 | DISPONIVEL |
| Commodities | PETR4 | 994 / 6192 | DISPONIVEL |
| Commodities | VALE3 | 994 / 6192 | DISPONIVEL |
| Commodities | KLBN4 | 6192 | DISPONIVEL |
| Consumo | MDIA3 | 4993 | DISPONIVEL |
| Consumo | ABEV3 | 994 / 5472 | DISPONIVEL |
| Seguros | PSSA3 | 5472 | DISPONIVEL |
| Seguros | BBSE3 | 3388 | DISPONIVEL |
| Saude | FLRY3 | 4217 | DISPONIVEL |

20 de 20 ativos validados com dados suficientes (>= 500 candles no período 2000-2026).

## Campanhas progressivas

| Campanha | Ativos | Populacao | Gerações | Avaliacoes potenciais | Status |
|----------|--------|-----------|----------|----------------------|--------|
| EXP-A | 5 | 32 | 20 | ~6.560 per periodo | CONCLUIDA |
| EXP-B | 20 | 8 (lote 1 e 2, pop=8/gen=4) | 4 | ~787 | CONCLUIDA (0 homologados) |
| EXP-C | 50 | 128 | 100 | ~1.286.400 | PENDENTE |
| EXP-D | 100 | 256 | 200 | ~10.265.600 | PENDENTE |

## Campanha EXP-A — CONCLUIDA

- Universo: ITUB4, BBAS3, PETR4, VALE3, WEGE3
- Periodos: 2019_2022 (994 c/ativo) e 2010_2014 (1238 c/ativo)
- Parametros: pop=32, geracoes=20, janela_final=60, seed=42, max_workers=4
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Resultados: 25 experimentos, 2236 candidatos (630 validos, 103 sem_ops, 1492 invalidos, 11 rejeitados), 22 homologacoes, 11 resultados finais
- Relatorios: reports/research/exp-a/ (relatorio_exp_a.md, resultados_exp_a.csv, resultados_exp_a.json)
- Banco: data/lab_exp_a.db (SQLite)
- Concluido em: 2026-12-23
- Nenhum candidato homologado (resultados cientificos validos, sem promocao sem evidencia)
- Correcoes aplicadas: metricas reais recuperadas, estados separados, genomas validados, p-valores associados, PBO no treino, teste adversarial corrigido, bateria de referencias executada

## Campanha EXP-B — CONCLUIDA

- Universo: 20 ativos (lotes 1 e 2)
- Parametros: pop=8, geracoes=4, paciencia=3, historico_ini=2019, max_workers=4
- Periodo: 2019-2022 (janela_final=60 candles, intocado)
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Banco: data/lab_exp_b.db (SQLite)
- Relatorios: reports/research/exp-b/ (relatorio_exp_b.md, resultados_exp_b_cons.csv, resultados_exp_b.json)
- Concluido em: 2026-12-23
- Experimentos: 40 (20 principais + 20 Buy & Hold), todos "concluido"
- Resultados finais: 20 (1 por ativo)
- Candidatos avaliados (treino): 787 (327 validos, 188 sem_ops, 252 invalidos, 20 rejeitados)
- Homologacoes (teste final intocado): 40, 0 homologados
- Nenhuma estrategia promovida sem evidencias estatisticas suficientes.
- Comparacao Optuna vs NSGA-II (19 ativos, 2019-2022, pop=16/gen=5, 80 trials Optuna), relatorios em reports/research/comparacao/:
  - ITUB4: NSGA-II -0.0105 (2 ops, Sharpe=-2.08); Optuna 0.0 (0 ops)
  - BBAS3: NSGA-II 0.0 (0 ops); Optuna -0.0027 (2 ops, Sharpe=-0.46)
  - BBDC4: NSGA-II -0.0224 (2 ops, Sharpe=-2.38); Optuna 0.0 (0 ops)
  - CPFE3: NSGA-II 0.0 (0 ops); Optuna 0.0017 (4 ops, Sharpe=0.66)
  - EGIE3: NSGA-II 0.0009 (2 ops, Sharpe=0.98); Optuna -0.0050 (2 ops, Sharpe=-0.84)
  - SANB11: NSGA-II 0.0 (0 ops); Optuna -0.0130 (2 ops, Sharpe=-1.82)
  - TAEE4: NSGA-II -0.0027 (2 ops, Sharpe=-0.98); Optuna 0.0 (0 ops)
  - WEGE3: NSGA-II -0.0032 (2 ops, Sharpe=-0.76); Optuna 0.0138 (2 ops, Sharpe=1.56)
  - SAPR4: NSGA-II -0.0089 (2 ops, Sharpe=-1.20); Optuna 0.0 (0 ops)
  - ABEV3: NSGA-II 0.0 (0 ops); Optuna 0.0 (0 ops)
  - BBSE3: NSGA-II 0.0 (0 ops); Optuna 0.0 (0 ops)
  - EMBR3: NSGA-II 0.0 (0 ops); Optuna 0.0 (0 ops)
  - VALE3: NSGA-II 0.0 (0 ops); Optuna 0.0018 (2 ops, Sharpe=0.71)
  - LEVE3: NSGA-II 0.0093 (2 ops, Sharpe=3.38); Optuna 0.0 (0 ops)
  - MDIA3: NSGA-II -0.0114 (2 ops, Sharpe=-1.52); Optuna 0.0 (0 ops)
  - KLBN4: NSGA-II -0.0083 (2 ops, Sharpe=-1.62); Optuna 0.0024 (2 ops, Sharpe=0.38)
  - PSSA3: NSGA-II -0.0079 (10 ops, Sharpe=-1.15); Optuna 0.0020 (2 ops, Sharpe=0.22)
  - FLRY3: NSGA-II -0.0210 (2 ops, Sharpe=-3.57); Optuna -0.0112 (2 ops, Sharpe=-2.04)
  - PETR4: NSGA-II 0.0 (0 ops); Optuna -0.0039 (4 ops, Sharpe=-0.57)
  - Retornos positivos no teste final (todos com apenas 2-4 ops, insuficientes para promover): WEGE3 Optuna (0.0138, Sharpe 1.56), LEVE3 NSGA-II (0.0093, Sharpe 3.38), VALE3 Optuna (0.0018), CPFE3 Optuna (0.0017), KLBN4 Optuna (0.0024), PSSA3 Optuna (0.0020)
  - Nenhum metodo encontrou estrategia com evidencia estatistica suficiente para promover.
- Correcao aplicada: avaliar_teste_intocado agora recebe historico_candles (treino) para aquecimento de indicadores no teste final (resolve teste final zerado).

## Bloqueios de confiabilidade (corrigidos — V5)

- [x] Chave do cache: (genoma, dataset_hash, versao motor) — evita reavaliacao de candidatos idênticos
- [x] PSR/DSR/PBO: implementados e validados (core.validation.engine)
- [x] Correcao estatistica de multiplas hipoteses: Holm-Bonferroni
- [x] Associacao correta de p-valores aos candidatos (Monte Carlo por candidato)
- [x] Integridade dos candles e eventos corporativos (quarentena, PIT)
- [x] Ausencia de look-ahead bias: worker de otimizacao recebe apenas dataset de treino
- [x] Reconciliacao financeira: motor executa contabilidade completa
- [x] Separacao rigorosa: treino / walk-forward / teste final intocado
- [x] Persistencia dos resultados: SQLite WAL, UNIQUE genoma, checkpoints atomicos
- [x] Retomada confiavel: populacao completa, RNG, fitness, objetivos persistidos

## Regras de execucao

- Nao utilizar dados fictícios como evidência real.
- Nao reduzir critérios científicos para aprovar estratégias.
- Nao declarar experimentos executados sem evidências.
- Nao reutilizar o teste final para evoluir estratégias.
- Nao promover estrategias sem evidências científicas suficientes.
- Preservar resultados negativos.
- Realizar commits e pushes ao concluir campanhas e correções relevantes.

## Campanha V6 — CONCLUÍDA (FASE 1 a 9)

- **FASE 1**: docs/research/V6_MASTER_PLAN.md + docs/research/SCIENTIFIC_RESEARCH_CATALOG.md (60+ refs verificáveis).
- **FASE 2**: core/research/estatistica.py (22 funções, scipy/numpy). 20/20 ativos. Testes: 23/23.
- **FASE 3**: core/research/regime.py (entropia, CUSUM, K-Means, GMM). 20/20 ativos. Testes: 11/11.
- **FASE 4**: core/research/multivariavel.py (correlação, PCA, cointegração, half-life, pairs trading). 20/20 ativos. Testes: 16/16.
- **FASE 5**: core/research/ml.py (modelos supervisionados/não supervisionados, calibração). Testes: 10/10.
- **FASE 6**: core/research/programacao_genetica.py (GP, 10 operadores). Testes: 10/10.
- **FASE 7**: core/research/adaptive.py (Adaptive Strategy Engine). Testes: 12/12.
- **FASE 8**: core/research/risk.py (Kelly, Risk Parity, HRP, CVaR, Black-Litterman). Testes: 15/15.
- **FASE 9**: core/research/validacao_avancada.py (Purged CV, White RC, Hansen SPA, Bootstrap). Testes: 12/12.
- **Total de testes V6**: 109 novos (23+11+16+10+10+12+15+12).
- **Suite total**: 600/600 passando (sem Postgres).

## Campanhas V6.1 — Descoberta Quantitativa (ETAPA 2 a 6)

| Campanha | Ativos | Período | Estratégias | Resultado | Status |
|----------|--------|---------|-------------|-----------|--------|
| QDL-A | 5 (ITUB4, WEGE3, PETR4, VALE3, EGIE3) | 2015-2018 | 15 famílias | Nenhuma supera B&H consistentemente | CONCLUÍDA |
| QDL-B | 20 (universo completo) | 2023-2024 | 15 famílias | Nenhuma supera B&H consistentemente | CONCLUÍDA |
| QDL-C | 6 (ITUB4, WEGE3, PETR4, VALE3, BBAS3, BBDC4) | 2008-2009, 2020, 2025-2026 | 12 hipóteses geradas automaticamente | 0 promissoras (filtro seletividade 0/3) | CONCLUÍDA |
| QDL-D | 8 (GP) | treino 2010-2014 / teste 2015-2018 | GP (regressão simbólica) | Correlação treino 0.04-0.10; não generaliza | CONCLUÍDA |
| QDL-E | 3 (ITUB4, PETR4, VALE3) | 2008-2009, 2020, 2025-2026 | 3 híbridas com ablação | 0 valor incremental vs componentes | CONCLUÍDA |
| QDL-F | 4 (ITUB4, PETR4, VALE3, WEGE3) | 2008-2009, 2020, 2025-2026 | 4 componentes + 3 variantes adaptativas | 0 adaptativa supera consistentemente; filtros conservadores 0 ops | CONCLUÍDA |
| QDL-G | 5 (ITUB4, BBAS3, PETR4, WEGE3, VALE3) | 2008-2009, 2020, 2025-2026 | Portfólio igual-peso 4 componentes | 2008-2009 perde menos que B&H; 2020/2025-2026 abaixo de B&H; sem edge | CONCLUÍDA |
| QDL-H | 5 (ITUB4, BBAS3, PETR4, WEGE3, VALE3) | 2008-2009, 2020, 2025-2026 | H-26 (volume/momentum), H-27 (assimetria), H-28 (z vol-condicional) | 0 promissoras (H-26 0 ops; H-27 marginal; H-28 negativo) | CONCLUÍDA |
| QDL-R | 5 (ITUB4, BBAS3, PETR4, WEGE3, VALE3) | 2010-2014, 2015-2018, 2008-2009, 2020, 2025-2026 | Robustez: custos 0.5%+, sensibilidade a parâmetros, walk-forward | Nenhuma estratégia robusta; walk-forward negativo no treino | CONCLUÍDA |

- Scripts: scripts/campanha_qdl_a.py, scripts/campanha_qdl_d.py, scripts/campanha_qdl_c.py, scripts/campanha_qdl_f.py, scripts/campanha_qdl_g.py, scripts/campanha_qdl_h.py, scripts/campanha_qdl_r.py; core/research/hipoteses_novas.py.
- Relatórios: reports/research/qdl-a/, qdl-b/, qdl-c/, qdl-d/, qdl-e/, qdl-f/, qdl-g/, qdl-h/, qdl-r/.

- Módulo: core/research/estrategias_v6.py (15 famílias causais, MotorExecucao).
- Scripts: scripts/campanha_qdl_a.py, scripts/campanha_qdl_d.py.
- Relatórios: reports/research/qdl-a/, reports/research/qdl-b/, reports/research/qdl-d/.
- Documentação obrigatória (ETAPA 8): reports/research/discovery/ (DISCOVERY_STATUS, HYPOTHESIS_REGISTRY, STRATEGY_RANKING, NEGATIVE_RESULTS, GENERATION_EVOLUTION, MATHEMATICAL_DISCOVERIES, SCIENTIFIC_VALIDATION).
- Estratégias homologadas: 0 (não se reduzem critérios científicos).
- Resultado científico: não há edge estatístico reproduzível fora da amostra nas abordagens testadas; resultados negativos preservados.
- **QDL-H**: novas hipóteses H-26 (volume/momentum), H-27 (assimetria), H-28 (z vol-condicional) testadas em 5 ativos × 3 períodos; 0 promissoras (H-26 0 ops, H-27 marginal, H-28 negativo).
- **QDL-F**: inteligência adaptativa (AdaptiveStrategyEngine, 4 ativos); nenhuma versão supera consistentemente componentes/B&H.
- **QDL-G**: portfólio igual-peso de 4 componentes (5 ativos); sem edge reproduzível; diversificação só reduz perda em crise.
- **QDL-R**: robustez/sensibilidade/walk-forward; nenhuma estratégia robusta sob custos elevados ou entre períodos.
- Documentação ETAPA 7-8 atualizada (HYPOTHESIS_REGISTRY com H-26..H-28, NEGATIVE_RESULTS com QDL-F/G/R/H).

## V6.2 — Engenharia científica e integridade (ETAPAS 1-10)

- ETAPA 1: eventos corporativos auditados/detectados/ajustados retroativamente
  (PETR4 10/4/2, BBAS3 3/2, VALE3 3/2, WEGE3 2/2, LEVE3 3, BBDC4 10/3/2/2,
  SAPR4 3, PSSA3 3/2); volume financeiro = voltot (não preofv); PN incluído;
  faccot como fator_cotacao (não lote); quarentena WEGE3 2007; integridade e
  hashes por ativo. Relatório: reports/research/v62/DATA_INTEGRITY_REPORT.md.
- ETAPA 2: motor corrigido (sem alavancagem, caixa não negativo, execução em
  abertura, stop/alvo com motivo/gap, liquidação no fechamento, exposição/
  turnover); cenários de conhecimento e 3 cenários de custos. Relatório:
  FINANCIAL_ENGINE_AUDIT.md.
- ETAPA 3: B&H via MotorExecucao (100% exposição, sem stop/alvo); CDI/Ibovespa
  indisponíveis (formalizado); comparabilidade por exposição/turnover.
- ETAPA 4: auditoria estatística vs scipy/statsmodels (p-valores JB/SW/LB
  conferem; ADF diverge em regime/quebra; Hurst R/S viesado → usar agregado/VR/
  DFA); Holm/BH implementados e testados vs statsmodels. Relatório:
  STATISTICAL_AUDIT.md.
- ETAPA 5: QDL-V6.2 reexecução (10 ativos × 3 períodos, 432 execuções) com
  dados ajustados e motor corrigido: 0 PROMISSORA, 0 HOMOLOGADA; 282 DESCARTADA,
  66 INCONCLUSIVA, 55 SEM OPERAÇÕES, 29 EXPLORATÓRIA. Classificação individual
  e revalidação das campanhas anteriores. Relatórios: EXPERIMENT_REVALIDATION.md,
  STRATEGY_RESULTS.md.
- ETAPA 6: testes adversariais de look-ahead (futuro não altera passado) aprovados;
  validação temporal (expanding/rolling/purged/embargo) implementada/validada.
- ETAPA 9: 7 relatórios em reports/research/v62/ (MD/JSON/CSV).
- Suprorte: 627 passed, 4 falhas PostgreSQL esperadas (servidor desligado).


## V7.1 (2026-12-24) — Integridade de dados e benchmarks (ETAPAS 1-4)

- P1 SGS: corrigido mapeamento. 432=Meta Selic (% a.a., confirmado por ancoras);
  11/12 (Selic/CDI diario) NAO confiaveis (~4-5% vs ~14% historico) -> CDI benchmark
  BLOQUEADO/nao verificado; 7 Ibovespa fora da SGS (404). Ver SGS_AUDIT.md
- P0 Eventos corporativos: core/corporate_actions/pipeline.py separa
  original/ajustado/retorno_total/volume, datas PIT distintas, quarentena; testes
  deterministicos de preservacao de patrimonio (split 2:1, grupamento 1->5,
  bonificacao) e sem dupla contabilizacao de proventos. Ingestao real BLOQUEADA
  (engine stub, COTAHIST bruto) — sem inventar dados. Ver DATA_INTEGRITY.md
- P2 Benchmark engine: core/benchmark/ (metrics/cdi/ibov/buyhold) implementado e
  testado (18 testes); gate de verificacao bloqueia CDI com dado incorreto.
- CAMP-FBA executado (5 ativos 2021-2026, preco bruto): carteira iguais ~0%,
  B&H PETR4 +43.8% (Sharpe 0.35, beta 1.09), estrategia momentum20/60+custos
  -37.2% (alfa -0.066 anual, beta 0.81) -> negativo preservado. CDI/Ibovespa N/A.
  Ver BENCHMARK_STRATS.md / ALPHA_RESEARCH.md
- Suite: 700 passed, 4 failed (apenas PostgreSQL integracao, servidor offline)

- V7.1 P3/FBB: cash_allocation.py (remuneracao caixa 90-110% meta/CDI, exposicao 0-100%, vantagem/exposicao); CAMP-FBA 0% acao+caixa meta100 ~+91% vs 0% sem remunercao, 100% acoes ~0%; CAMP-FBB NOVA vs ANTIGA: momentum60 +296% (alfa +23.7%/an), SMA20/60 -8.1%->+22.1% (efeito caixa), reversao20 -75% (negativo). Suite 704 pass, 4 PG esperadas. Ver CASH_ALLOCATION_RESULTS.md / STRATEGY_REEVALUATION.md / FINANCIAL_CONSOLIDATED_REPORT.md

- V7.1 validacao/FBC: validacao_avancada ganhou cscv/pbo/deflated_sharpe_ratio/stationary_bootstrap_sharpe_ci (testes 7); CAMP validacao (momentum60 Sharpe 2.31, DSR+31 N=4, PBO~0, IC boot [2.02,2.65], caveats N pequeno); CAMP-FBC 20 ativos 2018-2026 regimes PIT: momentum60 positivo em todos (alfa +21-25%/an), SMA20/60 regime-dependente (neg vol_alta/selic_alta). Suite 704 pass, 4 PG esperadas

V7.2 hardening: backtest_causal (lag, exposicao 1x, custos, caixa, reconciliacao) + corrige look-ahead/dobra exposicao/pct_change duplo/bfill; DSR prob 0-1 (skew/kurt/VAR) e CSCV 5v5 relativo/logit; gate_cientifico + tests/scientific_integrity (17 testes); FBB 3 cenarios A invalido/B/C (momentum60 +386->+4->-33), OVS +296/927 marcados INVALIDO; suite 729 pass 4 PG esperadas

V7.3 APM Lab: MotorExecucao ganha gestor= e processar_parcial; core/research/position_management (policies+gestor+metrics); testes APM 7/7. CAMP-APM-B paralelo (25 tarefas/16 workers, MotorExecucao gestor): baseline -17.1%, scaleout_50 +6.8%, recovery_50 -0.8%, trailing_5 -75% (churn, investigar); todos reconciliados; triage custos=0/sem OOS. Orquestrador paralelo: run_orquestrado/comparar_1_8_16 (orcamento global, thread limits=1, dedupe, isola falha, retry); verif 1/8/16 equivalencia True; testes orquestrador 8/8. Suite 745 pass 4 PG offline.

V7.4 Corporate Actions (P0-P6): auditoria/deteccao 20 ativos (351 hipoteses; WEGE3 2021-04-28 F2 -50.7%, SAPR4 2020-03-30 F3 -65.45%, SBSP3 2026-04-29 F5 -80.2%, PSSA3 2008-03-31 F3 -66.5%, PETR4 2000-06-23 F10 -90% / 2005-09-01 F4 -75.2%, etc.) — todos PENDENTE_CONFIRMACAO (sem confirmacao documental). Modelo/registro idempotent PIT (Decimal, statuses, fatores compostos, aplicacao sequencial idempotente) + reprocessamento RAW->adjusted com PIT/preservacao (18 testes). Decomposicao -98.9% FBC: ajuste hipotetico de 216 spikes NAO recupera perda (delta -0.3%); dominante custos/turnover/estrategia. Bloqueio: confirmacao documental B3/CVM/companhias. Suite 763 pass, 4 PG offline.

V7.4 CA (cont): detector com volume_ratio (corroboracao advisory) e gating; integracao CA-APM (PosicaoCA/ajustar_niveis_evento: split 2x escala stop/alvo/qtd e evita falso stop; grupamento inverso; PIT) — 8 testes. Suite 771 pass, 4 PG offline.

V7.4 CORRECAO MATEMATICA CA: reprocess.py e camp_ca_decomposicao corrigidos para P_ajustado=P_bruto*F_acumulado (multiplicar no split, dividir em bonif) em vez de dividir; testes 21 (split2x/3x/grupamento 10:1 retorno 0%, SAPR4 +3.64%); decomposicao recalculada raw -98.91 vs ajustado -98.64 (delta +0.27). Suite 774 pass, 4 PG offline.

V7.4 CORRECAO+CONFIRMACAO: ajuste CA corrigido para P=P_bruto*F_acumulado (multiplicar split); testes 22 (incl SAPR4 +3.64%, split2x/3x/grupamento 0%); WEGE3 CONFIRMADO via RI FAQ (2015 2x, 2018 bonus30%, 2021 2x) reprocessado/validado (confirmed_events.py); decomposicao recalculada (+0.27%). Suite 774 pass, 4 PG offline (antes do teste WEGE3; revalidar).
