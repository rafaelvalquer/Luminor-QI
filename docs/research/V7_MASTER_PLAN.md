# V7_MASTER_PLAN.md — Plano Mestre V7 (Multifactor & Fundamental Intelligence)

> Referência: V6.2 (commit b659b6a+). Este documento consolida o plano V7 e o
> status de execução. Princípio: **IMPLEMENTADO ≠ TESTADO ≠ VALIDADO ≠
> HOMOLOGADO**. Resultados negativos são conhecimento.

## 1. Missão
Transformar o laboratório em plataforma de inteligência multifatorial, investigando
se fundamentos, macroeconomia e fatores geram capacidade preditiva incremental
vs versões técnicas. Usar MotorExecucao como fonte única; sem look-ahead; sem
inventar dados; sem reduzir critérios; sem operações reais; CPU convencional;
trabalho autônomo; commits/pushes.

## 2. Fases (resumo e entregáveis)
- **Fase 0 — Consolidação V6.2:** (concluído em `reports/research/v62/V7_FASE0_CORRECOES.md`)
  dados ajustados/hashes, motor reconciliado, otimização sem bônus de operações/
  NSGA-II real/fallback identificado, validação sem sobreposição na composição/
  aninhado sem vazamento. Pendências: remuneração de caixa (CDI) e dados
  fundamentais/macro (Fases 1/2).
- **Fase 1 — Fundamental Data Engine:** motor CVM (DFP/ITR/FRE/IPE/CAD), schema
  com procedência temporal, **Fundamental PIT Engine** (`core/fundamental`,
  reutilizando `PointInTimeManager`), indicadores setor-aware (bancos/seguradoras
  sem dívida bruta/EBITDA industrial), coleta legítima (licença/ disponibilidade).
  Entregáveis: modelo, coleta, auditoria, coverage, CAMP-A.
- **Fase 2 — Macro Engine:** BCB SGS/IBGE, metadados (freq/unidade/fonte/referência/
  divulgação/revisões), vintages (quando ausentes, limitar e excluir de PIT
  estrito), regimes causais (HMM/Markov/change-point; sem suavização futura).
  Entregáveis: cliente, metadados, regimes, CAMP-E.
- **Fase 3 — Multifactor Research:** fatores VALUE/QUALITY/GROWTH/MOMENTUM/
  LOW_VOL/PROFITABILITY/FINANCIAL_STRENGTH/SIZE/INVESTMENT; normalização
  (rank/percentil/z robusto/MAD/winsor/setor/histórico/neutralização; só dados
  disponíveis; preservar extremos legítimos).
- **Fase 4 — Factor Discovery Lab:** IC/RankIC, ICIR, estabilidade, decils,
  monotonicidade, correlação/MI, valor incremental, IC por horizonte (5/10/20/60/
  126/252), p-valores corrigidos; interações com ablação.
- **Fase 5 — Estratégias V7-EXP-01..18:** value, quality, GARP, Q+V, V+M,
  momentum fundamentalista, deterioração, reação a resultados (PEAD), rotação
  setorial, força relativa fundamental, retornos residuais (PCA/fatorial),
  arbitragem multifatorial (multiativo, sem descoberto simplista), defensiva,
  probabilidade condicional, adaptativa, ML, GP, portfólio.
- **Fase 6 — ML e descoberta matemática:** modelos lineares/não lineares,
  alvos (absoluto/excedente CDI/Ibovespa/setor/ranking/probabilidade/drawdown/
  deterioração), GP/regressão simbólica com penalização (complexidade, instabilidade,
  turnover, sensibilidade, sobreajuste, amostra), avaliação no MotorExecucao.
- **Fase 7 — Inteligência adaptativa V7:** Mixture of Experts/BMA/ensemble/stacking/
  ponderação dinâmica/contextual bandits; decisões (aumentar/manter/reduzir/não
  operar/excluir); não operar fundamentado vs caixa remunerado.
- **Fase 8 — Portfolio Intelligence:** capital compartilhado; EW/MV/ERC/HRP/
  Markowitz regularizado/Black-Litterman/CVaR/robust/vol targeting; limites,
  liquidez, correlação, turnover, drawdown; rebalanceamento (semanal→condicionado)
  e custos; patrimônio diário consolidado.
- **Fase 9 — Campanhas:** CAMP-A..L progressivas; universo 20 → 50 → 100 → histórico
  (incl. deslistados, sem viés de sobrevivência); períodos 2008/2010-14/2015-16/
  2020/inflação/Selic/recentes; cobertura real por fonte/empresa/indicador.
- **Fase 10 — Validação científica:** walk-forward/expanding/rolling/nested/purged/
  embargo/block & stationary bootstrap/MC/CSCV/PBO/PSR/DSR/WRC/Hansen SPA/Holm/FRD;
  não usar teste para escolher fatores/modelos/parâmetros/pesos/horizontes/critérios;
  registrar todas as tentativas; não compor janelas sobrepostas.
- **Fase 11 — Otimização progressiva:** sequência validar→fatores→sinais→estratégias→
  hipóteses→otimizar→combinar→evoluir→generalizar→portfólio; orçamentos
  efetivamente equivalentes; contabilizar avaliações internas; Ryzen 9 5950X com
  paralelismo controlado, cache, checkpoints, retomada, dedup, persistência.
- **Fase 12 — Knowledge Engine V7:** registrar fatores/hipóteses/modelos/estratégias/
  expressões/linhagens/fundamentos/regimes/resultados/limitações/hashes/commit/seed;
  identificar redundantes/complementares/contexts/instáveis/rejeitadas/aprofundar;
  gerar hipóteses falsificáveis a partir de resultados.
- **Fase 13 — Relatórios:** arquivos obrigatórios em `docs/research/` e
  `reports/research/v7/` (MD/CSV/JSON), sem brutos redistribuídos/proibidos;
  atualizar PROJECT_STATUS/RESEARCH_STATUS.
- **Fase 14 — Classificação/homologação:** INVÁLIDA/SEM ATIVIDADE/INCONCLUSIVA/
  DESCARTADA/EXPLORATÓRIA/PROMISSORA/HOMOLOGADA/DETERIORADA; homologar só com
  evidência integral (expectativa líquida, robustez OOS, custos, risco, estabilidade,
  amostra, significância, generalização, benchmark, sem vazamento, reprodutibilidade);
  não exigir homologada para campanha concluída.
- **Fase 15 — Execução/automação:** fluxo contínuo COLETAR→VALIDAR→FATORES→
  HIPÓTESES→TESTAR→ESTRATÉGIAS→BACKTEST→VALIDAR→COMPARAR→REGISTRAR→REFINAR→
  EVOLUIR→PRÓXIMA; 8 agentes + coordenador (branches/worktrees, sem conflitos);
  commits após entregas; checkpoints.

## 3. Estado atual (2026-12-24)
- Fase 0: concluída (correções e testes).
- Fase 1: motor/schema/PIT/indicadores implementados (`core/fundamental`); coleta
  CVM **bloqueada/verificável** (endpoints consultados 404; sem dados reais).
  Fundamentais: PENDENTE.
- Fase 2: cliente BCB SGS implementado (dados reais acessíveis); regimes causais
  implementados; vintages: limitação registrada.
- Fase 3/4: CAMP-B executado com fatores de preço (real) e macro (BCB real);
  fundamentais pendentes. Ver `reports/research/v7/`.
- Fases 5-15: início condicional à validação de dados/fatores (campanhas progressivas).

## 4. Regra de ouro
Não há sucesso por quantidade de código/testes; apenas evidência reproduzível de
vantagem líquida OOS. Sem dados reais → bloqueio registrado, sem inventar.
