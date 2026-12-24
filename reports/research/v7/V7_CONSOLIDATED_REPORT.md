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

## 4. Fases 3/4 — Fatores e Factor Discovery (CAMP-B + inferência)
- Fatores de PREÇO (momentum/low-vol) e MACRO (Selic/CDI nível) com dados reais
  (COTAHIST + BCB). Fundamentais: PENDENTE (CVM bloqueado).
- CAMP-B (`FACTOR_RANKING.{md,csv,json}`): 241 IC; price factors IC negativo
  → DESCARTADA; macro nível +0,012 (n=1) EXPLORATÓRIA.
- **Inferência formal** (`scripts/v7_fator_inferencia.py` → `FACTOR_INFERENCE.*`,
  2015-2026, ~2900 datas, IC transversal por data, ICIR, t, **Holm-Bonferroni**,
  estabilidade 2-metades):
  - `preco:momentum_126` H20/H60: IC +0,031/+0,041, t=5,95/7,44, Holm p≈0
    (significativo) MAS `estavel_2saes=False` → **EXPLORATÓRIA** (não promovido).
  - `preco:momentum_20` H5/H60: IC ~0, marginal → EXPLORATÓRIA/DESCARTADA.
  - `low_vol_20`/`vol_60`: IC negativo significativo (t −3 a −8, Holm 0) → DESCARTADA.
  - interações/ablação ampliadas (3 pares de preço + macro×momentum):
    - interação `low_vol_20 × vol_60`: H20 IC +0,0245 t=4,59 Holm 7,9e-05 2-saes True;
      H60 IC +0,0383 t=7,03 Holm 4,8e-11 2-saes True → **PROMISSORA** (cruzar/engine OOS).
      Cautela: ambos são medidas de volatilidade → pode ser efeito não-linear de volatilidade, não interação ortogonal.
    - `momentum_126 × low_vol_60`: H20/H60 IC negativo sig. (t −5,9/−8,0) → DESCARTADA.
    - `momentum_20 × low_vol_20` e `low_vol_20 × vol_60` (H5/H60): ~0 / marginal → EXPLORATÓRIA.
    - macro×momentum_20: alinhamento macro causal (T>0) agora funciona; H5 DESCRITADA (t −2,9), H60 EXPLORATÓRIA (t=2,4 instável).
  - macro nível: IC +0,009, t=0,4 (não sig.) → EXPLORATÓRIA.
  - Resultado: **0 PROMISSORA confirmada OOS**; a interação low_vol_20×vol_60 H20 é
    **sugestiva** in-sample/OOS parcial mas não confirmada (frac+ 0,56); restante
    EXPLORATÓRIA/DESCARTADA. Nenhum fator HOMOLOGADO.
- Limitação: interações/ablação ampliadas e ML/GP ainda pendentes; fundamentoais pendentes; cautela de collinearidade (fatores de vol correlacionados).

### Validação out-of-sample rigorosa (`scripts/v7_fator_walkforward.py` + `core/research/fator_validacao.py`)
- Walk-forward com **separação treino/validação/teste**, **PURGE** de labels h-dias
  que invadem o teste, IC só no teste, **Newey-West (HAC)**, **bootstrap por blocos**
  e IC com **retornos não sobrepostos** (passo=h), agregado sobre 11 folds purgados.
  Transparência: a janela 2015-2026 já foi usada em in-sample → este é um
  **held-out final por purga/embargo**, não um período nunca pesquisado.
- `inter_lowvol20_x_vol60` H20: IC_no +0,0449, **t_HAC 1,97**, BB 95% [0,0089; 0,0899]
  exclui 0, mas frac+ 0,56 (<0,60) → **sugestivo, não confirmado** (PROMISSORA_OOS=False).
  H5/H60 não significativos (t_HAC 0,82/1,43; BB inclui 0).
- `mom126`: t_HAC 0,34–0,80 em todos os horizontes, BB inclui 0, ~50% positivos →
  **não significativo OOS** (o momentum_126 in-sample não sobrevive à validação rigorosa).
- Veredito: nenhum fator confirmado OOS com critério conservador (IC_no>0, t_HAC>1,96,
  BB exclui 0, frac+≥0,60). A interação H20 é a mais próxima (sugestiva).
- Correções metodológicas aplicadas: embargo/purge real (labels sobrepostos removidos),
  separação treino/validação/teste, retornos não sobrepostos, HAC/block bootstrap;
  identificação SGS: 432=Meta Selic (confirmado), **11/12 (Selic/CDI diário) NÃO
  confiáveis** (retornam ~4-5% vs historico ~14% em 2015/2023) → CDI benchmark
  BLOQUEADO/não verificado; **eventos corporativos NÃO aplicados** (engine
  vazio/stub; COTAHIST bruto; retornos de preço, sem proventos) → limitação
  registrada em DATA_INTEGRITY.md.

## 4b. V7.1 — Integridade de dados e motor de benchmarks (ETAPAS 1-4)

- **SGS (P1)**: correção de identificação. **432 = Meta Selic** (% a.a., confirmado
  por âncoras: 11.75→14.25 em 2015). **11/12 (Selic/CDI diário) NÃO são confiáveis**
  neste ambiente (retornam ~4-5% constante vs historico ~14%). CDI benchmark
  **BLOQUEADO/não verificado** (gate em `scripts/camp_fba_cdi.py`); ver
  `SGS_AUDIT.md`. Série 7 (Ibovespa) não está na SGS (404) → fonte dedicada.
- **Eventos corporativos (P0)**: `core/corporate_actions/pipeline.py` separa
  original/ajustado-capital/retorno-total/volume, com datas PIT distintas e
  quarentena. Testes determinísticos comprovam preservação de patrimônio em
  desdobramento 2:1, grupamento 1→5, bonificação e **sem dupla contabilização** de
  proventos. **Ingestão de eventos reais BLOQUEADA** (engine vazio/stub; COTAHIST
  bruto, `faccot` identidade) → não inventado; ver `DATA_INTEGRITY.md`.
- **Benchmark Engine (P2)**: `core/benchmark/` — `metrics` (Sharpe/Sortino/Calmar,
  alfa/beta Jensen com HAC, TE, IR, capture ratios, ES, Ulcer, recovery, Omega),
  `cdi` (composição diária, cenarios 90/100/105/110% + verificação de identidade),
  `ibov` (curva/métricas; fonte dedicada), `buyhold` (patrimônio, proventos,
  reinvestimento, reconciliação, sem dupla contabilização). Testes (18).
- **CAMP-FBA (executado)**: comparação em 5 ativos (2021-2026, preço bruto):
  carteira iguais ~0% (proxy mercado), B&H PETR4 +43.8% (Sharpe 0.35, beta 1.09),
  estratégia exemplo momentum20/60 com custos **-37.2% (alfa -0.066 anual, beta 0.81)**
  → negativo preservado. CDI/Ibovespa N/A (bloqueados/inauteis). Ver
  `BENCHMARK_STRATS.md`.
- **P3 Capital ocioso / alocação (executado)**: `core/benchmark/cash_allocation.py`
  remunera só o caixa (nunca em dobro; testado) com políticas CDI/meta 90-110% e
  exposição 0-100%; função de decisão (vantagem = retorno_líq − CDI − risco). 
  CAMP-FBA: 0% em ações com caixa na Meta Selic **+91%** (vs 0% sem remuneracao);
  100% ações ~0%. Efeito: estratégias seletivas não são mais penalizadas por
  capital parado. (Meta Selic usada como proxy — não é CDI/rendimento recebido.)
- **CAMP-FBB (executado)**: reavaliação NOVA vs ANTIGA (5 ativos, 2021-2026, preço
  bruto): momentum-60 **+296%** (Sharpe 2.56, alfa +23.7%/ano vs iguais) — forte,
  mas janela de alta + Selic alta, sem OOS/proventos; SMA-20/60 **−8.1% → +22.1%**
  (ganho majoritariamente por remunerar caixa no time-out); reversão-20 **−75%**
  (negativo preservado). mom_risco ajustado ao risco (não redundante). Diferenças
  explicadas por custos/caixa/exposição/métricas. Ver `STRATEGY_REEVALUATION.md`.

## 4c. V7.1 — Validação robusta (CSCV/PBO/DSR) e CAMP-FBC 20 ativos/regimes

- **Validação (ETAPA 18)**: `validacao_avancada.py` ganhou `cscv`, `pbo`,
  `deflated_sharpe_ratio` (DSR) e `stationary_bootstrap_sharpe_ci`. CAMP-FBA validação
  (5 ativos, 2021-2026): momentum-60 Sharpe 2.31; DSR +31 com N=4 (mas cai muito com
  N maior); PBO~0 (N=4, otimista); IC bootstrap Sharpe [2.02, 2.65]. **Caveats**: N
  pequeno, janela única, preço bruto; passar estes testes ≠ homologação e o
  walk-forward purgado já mostrava sinal borderline.
- **CAMP-FBC (ETAPA 36, executado)**: 20 ativos, 2018-2026, regimes **PIT**
  (volatilidade trailing 60 e mediana expanding de Meta Selic — sem futuro).
  - `momentum_60`: positivo em **todos** os regimes (vol_alta +64.9%, vol_baixa
    +523%, selic_alta +300%, selic_baixa +157%; alfa +21,6% a +24,6%/ano; β 0,35).
  - `sma_20_60`: regime-dependente — negativo em vol_alta (−15,7%) e selic_alta
    (−1,3%), positivo em vol_baixa (+55%) e selic_baixa (+23,5%).
  - Caveats: preço bruto (sem proventos/eventos), janela única 2018-2026 (alta +
    Selic alta), sem split OOS; não homologar por um único regime.

## 4d. V7.2 — Hardening científico/financeiro (P0/P1/P4/P5)

- **P0 look-ahead/exposição/alfa/bfill corrigidos** (`LOOKAHEAD_AUDIT.md`): novo motor
  `core/benchmark/execucao.py::backtest_causal` (sinal T→execução T+1; exposição 1×:
  `num + (1-e)·r_cx`); corrige dupla aplicação de exposição, `mkt.pct_change()` em
  retornos e `bfill` (agora ffill, início=0). Testes adversariais: causalidade
  (futuro não altera passado), lag evita retorno do mesmo dia, exposição 1× (100%≡B&H,
  50%≡0.5·média), reconciliação com custos, sem bfill.
- **P1 motor/reconciliação**: `FINANCIAL_RECONCILIATION.md`; `backtest_causal` retorna
  `reconciliado` (patrimônio=equity+caixa) e custos descontados; buyhold/cash_allocation
  reconciliados e sem dupla contabilização.
- **P4 DSR/CSCV/PBO corrigidos** (`VALIDATION_CSCV_DSR.md`): DSR agora é **probabilidade
  em [0,1]** (Bailey/LdP com skew/kurtosis e VAR de Sharpes; defla com N; N=500 → ~0,004),
  CSCV simétrico 5-vs-5 (252 combos para 10 blocos) com ranking relativo/logit, PBO
  correto. O DSR=31,17 anterior era um z-stat, não probabilidade.
- **P5 gate científico + testes adversariais**: `core/research/gate_cientifico.py`
  (INVÁLIDO/EXPLORATÓRIO/INCONCLUSIVO/ELIGELIST) e `tests/scientific_integrity/`
  (17 testes: causalidade, contabilidade, benchmarks, gate).
- **CAMP-FBB corrigida (P6)** (`FBB_CORRECTED_RESULTS.md`, `OLD_VS_NEW_RESULTS.md`):
  3 cenários A antigo (INVALIDO)/B causal/C integral. momentum_60 **+386% (A) → +4% (B) →
  −33% (C)**; SMA −7%→−19%→−19%; reversão −91%→+8%→−62%. O "+296%/+927%" é **inválido
  para homologação** (preservado para auditoria). Todos reconciliados; custos aplicados.

## 5. Fases 5-11
- Estratégias V7-EXP, ML/GP V7, adaptativa, portfólio, otimização ampliada:
  pendentes de dados/fatores e infraestrutura. Execução progressiva após validação.

## 6. Classificação / homologação
- Nenhuma estratégia HOMOLOGADO em V7. **Nenhum fator confirmado OOS** com critério
  conservador (HAC/BB/não sobreposto/purga). A interação low_vol_20×vol_60 H20 é
  **sugestiva** (t_HAC 1,97, BB exclui 0, 56% positivos) mas não confirma; mom126 não
  sobrevive OOS. Restante EXPLORATÓRIA/DESCARTADA.
- Limitações críticas registradas: (i) **eventos corporativos não aplicados** (engine
  vazio/stub; COTAHIST bruto) → painel pode estar contaminado (ex.: SAPR4 2020-03-30);
  (ii) **SGS 11/12 (Selic/CDI diário) não confiáveis** (~4-5% vs ~14% histórico) →
  CDI benchmark bloqueado/não verificado; 432=Meta Selic OK; (iii) Ibovespa fora da
  SGS (404) → fonte dedicada necessária. Bloqueiam homologação até correção legítima.
- Resultados negativos/bloqueios preservados (`NEGATIVE_RESULTS.md`,
  `HYPOTHESIS_REGISTRY.md`, `MATHEMATICAL_DISCOVERIES.md`, `DATA_COVERAGE.md`,
  `DATA_INTEGRITY.md`, `SGS_AUDIT.md`).

## 7. Reprodutibilidade / próximos passos
- Scripts: `scripts/campanha_v7_campb.py`; testes `test_fundamental_pit.py`,
  `test_macro_regimes.py`; suíte completa.
- Próximos (V7.1, em ordem): (a) fonte legítima de eventos corporativos (licenciada)
  e de CDI/Selic diário correto + Ibovespa (B3) → destravar P0/P1 e benchmarks;
  (b) integrar benchmarks/CAPITAL OCIOSO/alfa ao MotorExecucao e reavaliar campanhas
  (FBB/FBC) com dados corrigidos; (c) CVM (se permitido) → fundamentais; (d) seguir
  fases 5-11 com validação rigorosa preservada.
