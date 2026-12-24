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
  - Resultado: **1 PROMISSORA** (interação low_vol_20×vol_60, H20/H60); restante EXPLORATÓRIA/DESCARTADA. Nenhum fator HOMOLOGADO.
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
  identificação SGS (11=Selic, 432=CDI) verificada; **eventos corporativos NÃO aplicados**
  (engine vazio/stub; retornos de preço, sem proventos) → limitação registrada.

## 5. Fases 5-11
- Estratégias V7-EXP, ML/GP V7, adaptativa, portfólio, otimização ampliada:
  pendentes de dados/fatores e infraestrutura. Execução progressiva após validação.

## 6. Classificação / homologação
- Nenhuma estratégia HOMOLOGADO em V7. **Nenhum fator confirmado OOS** com critério
  conservador (HAC/BB/não sobreposto/purga). A interação low_vol_20×vol_60 H20 é
  **sugestiva** (t_HAC 1,97, BB exclui 0, 56% positivos) mas não confirma; mom126 não
  sobrevive OOS. Restante EXPLORATÓRIA/DESCARTADA.
- Limitação crítica registrada: **eventos corporativos não aplicados** (engine vazio/stub;
  retornos de preço sem proventos) → o painel 2015-2026 pode estar contaminado por
  desdobramentos/proventos (ex.: SAPR4 2020-03-30). Bloqueia homologação até correção.
- Resultados negativos/bloqueios preservados (`NEGATIVE_RESULTS.md`,
  `HYPOTHESIS_REGISTRY.md`, `MATHEMATICAL_DISCOVERIES.md`, `DATA_COVERAGE.md`).

## 7. Reprodutibilidade / próximos passos
- Scripts: `scripts/campanha_v7_campb.py`; testes `test_fundamental_pit.py`,
  `test_macro_regimes.py`; suíte completa.
- Próximos: (a) validar/obtiver CVM (se permitido) → CAMP-A e fundamentais;
  (b) inferência formal + interações/ablação **feito** (ampliado); (c) cruzar a
  PROMISSORA low_vol_20×vol_60 com MotorExecucao (OOS) e testar rolagem/multívia
  para confirmar antes de qualquer promoção; (d) integrar fatores ao MotorExecucao;
  (e) macro/portfólio/ML/GP conforme fases.
