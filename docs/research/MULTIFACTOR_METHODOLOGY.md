# MULTIFACTOR_METHODOLOGY.md — Metodologia multifatorial (V7 / Fases 3-11)

## 1. Pipeline
COLETAR → VALIDAR → CONSTRUIR FATORES → NORMALIZAR → FORMULAR HIPÓTESES →
TESTAR CAPACIDADE PREDITIVA (IC) → COMBINAÇÕES/ABLACAO → ESTRATÉGIAS →
BACKTEST (MotorExecucao) → VALIDAR (WF/aninhado/purged/embargo/bootstrap) →
COMPARAR (benchmarks) → REGISTRAR → EVOLUIR.

## 2. Construção e normalização de fatores
- Fatores independentes, documentados, com definição e fonte dos inputs.
- Normalização: rank/percentil, z robusto (median/MAD), winsorização controlada,
  setorial/histórica, neutralização tamanho/setor; só dados disponíveis em ts;
  preservar extremos legítimos; registrar original vs transformado; ausentes ≠ 0.

## 3. Capacidade preditiva (Fase 4)
- IC (Spearman) e RankIC entre fator (cross-sectional por data) e retorno futuro
  (horizontes 5/10/20/60/126/252).
- Métricas: IC médio, ICIR (IC/mdev), estabilidade temporal, decis/quantis,
  monotonicidade, correlação/MI entre fatores, valor incremental (ablação).
- Inferência: n por célula, t/intervalos, correção Holm-Bonferroni/FRD sobre o
  universo completo (não só vencedores). Não usar teste para escolher.
- IC temporal (macro) vs transversal (ativos): distinguir e documentar.

## 4. Interações (Fase 4 item 12)
Pares Value+Quality, Value+Momentum, Quality+Growth, Profitability+LowVol,
FinStrength+Value, Growth+Momentum fundamental, Value+Regime, Quality+Juros,
Momentum+Liquidez, Crescimento+Margens, Valuation+Crescimento, Rentabilidade+
Endividamento. Ablação: medir contribuição incremental; eliminar redundantes.

## 5. Estratégias e backtest (Fase 5)
- Seleção/weighting cross-sectional por fator(es), com rebalancing frequency
  investigada; custos/slippage/liquidez/exposição via MotorExecucao.
- V7-EXP-12 (arb multiativo): execução multiativo real, sem descoberto simplista
  (aluguel/margem/disponibilidade/restrições).
- V7-EXP-14: probabilidade condicional + expectativa/distribuição/incerteza.
- V7-EXP-16/17: ML/GP com fitness financeiro (não só correlação), penalizações.
- V7-EXP-18: portfólio com capital compartilhado (não média de backtests).

## 6. Validação (Fase 10) e otimização (Fase 11)
- Walk-forward/expanding/rolling/nested/purged/embargo; block/stationary bootstrap;
  Monte Carlo, CSCV, PBO, PSR, DSR, WRC, Hansen SPA, Holm/FRD.
- Não compor janelas sobrepostas como independentes; não usar teste para escolher
  fatores/modelos/parâmetros/pesos/horizontes/critérios; registrar todas as tentativas.
- Otimização progressiva com orçamentos EFETIVAMENTE equivalentes (Optuna/NSGA-II
  real/GA/aleatório), contabilizando avaliações internas/sensibilidade; checkpoints,
  retomada, dedup, cache; paralelismo controlado (Ryzen 9 5950X).

## 7. Métricas e benchmarks (Fase 10 itens 25-26)
Bruto/líquido, CAGR, excesso (CDI/Ibovespa/setor), Sharpe/Sortino/Calmar, MDD,
ES, vol, beta/alpha, profit factor, expectativa, payoff, taxa acertos, operações
completas, exposição, turnover, custos, capacidade, estabilidade, sensibilidade,
ICIs/quantis para ranking; Brier/log-loss/calibração para probabilísticos.
Benchmarks: B&H, Ibovespa, CDI, caixa, igual peso, fatores, estratégias simples,
controles aleatórios; considerar exposição/custos/risco; não exigir vitória total.

## 8. Classificação/homologação
Estados (INVÁLIDA/SEM ATIVIDADE/INCONCLUSIVA/DESCARTADA/EXPLORATÓRIA/PROMISSORA/
HOMOLOGADA/DETERIORADA). Homologação só com evidência integral e sem vazamento/
reprodutibilidade; resultados negativos válidos são conhecimento.
