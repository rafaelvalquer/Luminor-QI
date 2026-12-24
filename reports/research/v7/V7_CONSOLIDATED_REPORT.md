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

### Validação out-of-sample (`scripts/v7_fator_walkforward.py` → `FACTOR_WALKFORWARD.*`)
- Walk-forward por ano de teste, treino até o ano anterior com **embargo de 1 ano**,
  IC calculado **somente no teste** (11 anos de teste × H5/H20/H60).
- `inter_lowvol20_x_vol60`: IC médio OOS positivo e crescente com o horizonte
  (H5 +0,0116 / H20 +0,0364 / H60 +0,0519), mas apenas **~64% dos anos de teste
  com IC>0** → sinal positivo em média, **não consistente ano a ano**.
- `mom126`: OOS médio positivo (H20 +0,0240) mas só 36–55% dos anos positivos →
  **não robusto OOS** (o momentum_126 in-sample não se confirma fora da amostra).
- Veredito: a interação permanece PROMISSORA in-sample, com OOS em média positivo
  mas inconsistentes → **não homologável**; candidata a rolagem/multívia e teste em
  ativo único/tempos alternativos antes de qualquer promoção.

## 5. Fases 5-11
- Estratégias V7-EXP, ML/GP V7, adaptativa, portfólio, otimização ampliada:
  pendentes de dados/fatores e infraestrutura. Execução progressiva após validação.

## 6. Classificação / homologação
- Nenhuma estratégia HOMOLOGADO em V7. **1 fator PROMISSORA in-sample** (interação
  low_vol_20×vol_60, H20/H60); OOS (walk-forward, embargo) tem IC médio positivo
  mas só ~64% de anos positivos → ainda **não homologável**, exige rolagem/multívia
  e teste em ativo único. Restante EXPLORATÓRIA/DESCARTADA.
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
