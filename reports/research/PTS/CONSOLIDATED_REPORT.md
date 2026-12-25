# CONSOLIDATED_REPORT.md (PTS - Professional Trading Strategies Lab)

Periodo: 2021-2026 | Ativos: 5 (ITUB4, BBAS3, PETR4, VALE3, WEGE3) + 20 (todos)
CDI medio: ~0.043%/dia (~11.4% a.a.) | Custos reais: 0,03% corretagem + 0,03% emolumentos + 0,10% slippage por lado (~0,26% round-trip)

---

## 1. RESUMO EXECUTIVO

**CRITICO: Nenhuma estrategia testada apresenta excedente sobre CDI (taxa risco-livre) apos custos.**

- turtle 20/10 sem_gestao: +18,76% absoluto, mas Sharpe excedente vs CDI = -0,86 (NDER)
- Turtle 20 ativos 2021-2026: +7,36% absoluto, tambem abaixo do CDI
- DSR excedente vs zero: 0,00% (sem evidencia estatistica de alfa positivo)
- Bootstrap IC 95% do Sharpe excedente: [-1,67, -0,05] (todo negativo)

Conclusao: **TODAS as estrategias testadas underperformam o CDI (risco-livre) no periodo 2021-2026.**
O alfa bruto positivo de algumas estrategias (turtle +14,44% a 0% custo) e menor que o custo de oportunidade de ficar em CDI.

Estrategias testadas (todas negativas vs CDI apos custos):
- Medias moveis (SMA, EMA, DEMA, TEMA, HMA, KAMA, etc.): -33% a -99%
- RSI, Momentum, Reversao media, Bollinger, MACD: -44% a -99%
- Breakout, Donchian, Turtle: -3% a -36% absoluto; negativos vs CDI
- Filtros profissionais (EMA200, ADX): melhoram mas nao tornam positivo vs CDI
- Estrategias hibridas (hybrid_a, hybrid_b, hybrid_c): -3% a +2% absoluto; tambem abaixo do CDI
- Estrategias condicionadas ao regime (regime_turtle, regime_reversao, regime_adaptativo): regime_reversao +6,98% (2021-2026) supera reversao_media pura +0,81%, mas ainda abaixo do CDI
- Gestao adaptativa (stop, alvo, trailing, realizacao parcial): nao ajuda vs CDI
---

### CAMP-PTS-Custo (Sensibilidade, custos corrigidos)
| Custo RT | breakout | turtle | adx | donchian 55 |
|----------|----------|--------|-----|-------------|
| 0,00% | -23,80% | **+21,82%** | -8,31% | -14,89% |
| 0,06% | -24,02% | **+20,28%** | -8,62% | -15,56% |
| 0,10% | -24,17% | **+19,26%** | -8,82% | -16,00% |
| 0,20% | -24,54% | **+16,76%** | -9,33% | -17,10% |
| 0,40% | -26,69% | **+2,78%** | -12,32% | -23,40% |
| 0,60% | -28,10% | -5,61% | -14,26% | -27,34% |

## 2. CAMPANHAS EXECUTADAS (RESUMO)

### CAMP-PTS-Triage (15 estrategias x 5 ativos, MotorExecucao, custos 0,26% RT)
Todas negativas apos custos. Melhor: breakout -12,06%.

### CAMP-PTS-Custo (Sensibilidade, custos corrigidos)
| Custo RT | breakout | turtle | adx | donchian 55 |
|----------|----------|--------|-----|-------------|
| 0,00% | -23,80% | **+21,82%** | -8,31% | -14,89% |
| 0,06% | -24,02% | **+20,28%** | -8,62% | -15,56% |
| 0,10% | -24,17% | **+19,26%** | -8,82% | -16,00% |
| 0,20% | -24,54% | **+16,76%** | -9,33% | -17,10% |
| 0,40% | -26,69% | **+2,78%** | -12,32% | -23,40% |
| 0,60% | -28,10% | -5,61% | -14,26% | -27,34% |

**Break-even: turtle ~0,5% RT. Custos reais (0,26%) estao abaixo do ponto de equilibrio.** Mas mesmo positivo, turtle underperform CDI.

### CAMP-PTS-APM (Gestao de posicao, custos 0,26% RT)
| Estrategia | Cenario | Retorno | Ordens | MaxDD |
|------------|---------|---------|--------|-------|
| turtle_trading | sem_gestao | **+18,76%** | 306 | 12,40% |
| turtle_trading | stop_alvo | +9,43% | 506 | 14,83% |
| breakout | stop_alvo | +2,94% | 176 | 12,58% |

**Melhor: turtle sem_gestao (+18,76%). Stop/alvo reduz retorno. Trailing ATR destroi (-42% a -65%).**

### CAMP-PTS-Optimizacao (Grid search)
- turtle 55/10 sem_gestao: -3,53% (300 trades)
- turtle 20/10 sem_gestao: -5,61% (306 trades, custos antigos)
- donchian 55: -12,99% (76 trades)

### CAMP-PTS-Hybrid (Estrategias hibridas, custos 0,26% RT)
| Estrategia | Retorno | Ordens | Observacao |
|------------|---------|--------|------------|
| hybrid_c (Mediana + inclinacao) | **+2,23%** | 10 | Positivo, mas poucos trades |
| hybrid_a (EMA9/21+EMA200+ADX) | -3,33% | 10 | Poucos trades |
| hybrid_b (Supertrend+volatilidade) | -12,69% | 190 | Negativo |

### CAMP-PTS-Regime (Estrategias condicionadas ao regime, custos 0,26% RT)
| Estrategia | 2021-2026 | 2008-2009 | 2020 | Ordens | MaxDD |
|------------|-----------|-----------|------|--------|-------|
| regime_turtle | -11,38% | +1,35% | +16,61% | 66/14/16 | 19,10% |
| regime_reversao | **+6,98%** | -2,67% | +4,18% | 162/40/28 | 11,21% |
| regime_adaptativo | -6,43% | -7,80% | +8,97% | 238/56/40 | 17,42% |
| turtle_trading | +18,76% | -0,41% | +28,79% | 306/80/40 | 12,40% |
| reversao_media | +0,81% | -4,65% | -3,44% | 352/90/48 | 11,09% |

**regime_reversao supera reversao_media pura em 2021-2026 (+6,98% vs +0,81%). Nenhuma estrategia condicionada ao regime bate CDI.**

### CAMP-PTS-StatSig (Significancia estatistica, turtle vs CDI)
- Sharpe anualizado: 0,3743
- Sharpe excedente vs CDI: **-0,8578**
- DSR excedente vs zero: **0,00%**
- PBO via CSCV: 33,33%
- Bootstrap IC 95%: [-1,67, -0,05] (todo negativo)
- **Conclusao: Turtle NAO bate CDI. Nenhuma estrategia testada apresenta alfa estatisticamente significativo sobre o risco-livre.**

### CAMP-PTS-WalkForward (Validacao OOS em 4 janelas temporais, custos 0,26% RT)
| Estrategia | Retorno medio | Retorno mediano | MaxDD medio | Ordens tot | N janelas |
|------------|---------------|-----------------|-------------|------------|-----------|
| turtle_trading | **+5,29%** | +3,88% | 28,30% | 610 | 4 |
| regime_reversao | **+3,02%** | -2,95% | 29,91% | 322 | 4 |
| regime_adaptativo | -2,93% | -1,82% | 33,36% | 470 | 4 |
| regime_turtle | -7,21% | -12,56% | 32,22% | 134 | 4 |
| reversao_media | -5,81% | -7,48% | 30,74% | 702 | 4 |

**Nenhuma estrategia de regime e robusta OOS o suficiente para bater CDI (~11,4% a.a.). Alta dispersao entre ativos e janelas (ex: PETR4 regime_reversao +81,44% em 2021-2026 mas -11,87% em 2021-2022).**

---

## 3. PRINCIPAIS DESCOBERTAS

1. **Nenhuma estrategia bate o CDI**: Turtle (melhor absoluta: +18,76%) tem Sharpe excedente vs CDI de -0,86. Ficar em CDI teria rendido ~92% no mesmo periodo (2021-2026).

2. **Custos nao sao o problema principal**: Mesmo a 0% de custo, a maioria das estrategias e negativa. O problema e a falta de alfa bruto suficiente para superar o custo de oportunidade do CDI.

3. **Menos trades = melhor**: stop/alvo/trailing aumentam custos e reduzem retorno. "sem_gestao" e a melhor configuracao para turtle.

4. **Trailing ATR destroi valor**: -42% a -65% (muitas saidas prematuras).

5. **Realizacao parcial nao melhora**: similar a stop/alvo fixo.

6. **Turtle e robusto entre periodos**: 2008-2009 (~0%, sobreviveu a crise), 2020 (+28,8%/+35,2%, pandemia), 2021-2026 (+18,8%). Mas todos abaixo do CDI no periodo principal.

7. **Kurtosis de 19,58**: retornos tem caudas gordas (nao-normais), invalidando testes de significancia padrao.

---

## 4. PIVOT NECESSARIO: ESTRATEGIAS CONDICIONADAS AO REGIME (P5-21)

Como nenhuma estrategia simples bate o CDI consistentemente, o proximo passo e implementar estrategias condicionadas ao regime:

- **Caixa em CDI quando nao ha vantagem estatistica**: so investir quando o sinal tiver confianca suficiente
- **Regime de tendencia vs lateral**: momentum em tendencia, reversao em lateral, CDI quando incerto
- **Filtro de volatilidade**: reduzir exposicao em alta volatilidade, aumentar em baixa
- **Regime macroeconomico**: usar dados de Selic/CDI, inflacao, emprego para filtrar sinais

Hipotese: uma estrategia que fica em CDI a maior parte do tempo e so opera quando ha edge estatistico pode superar o CDI.

---

## 5. RELATORIOS GERADOS

- reports/research/PTS/PTS_STATUS.md
- reports/research/PTS/INDICATOR_AUDIT.md
- reports/research/PTS/SUPERTREND_AUDIT.md
- reports/research/PTS/CONSOLIDATED_REPORT.md
- reports/research/PTS/pts_triagem_5ativos_2021_2026.json
- reports/research/PTS/pts_triagem_20ativos_2021_2026.json
- reports/research/PTS/pts_motor_5ativos_2021_2026.json
- reports/research/PTS/pts_custo_sensibilidade.json
- reports/research/PTS/pts_apm_gestao.json
- reports/research/PTS/pts_optimizacao.json
- reports/research/PTS/pts_hybrid.json
- reports/research/PTS/pts_turtle_oos.json
- reports/research/PTS/pts_turtle_20ativos.json
- reports/research/PTS/pts_turtle_statsig.json
- reports/research/PTS/pts_regime.json

---

## 6. PROXIMOS PASSOS VIAVEIS

### Imediatos (alta prioridade):
1. Endereçar P0 pendentes: eventos corporativos (WEGE3, SAPR4, BBAS3, SBSP3, PETR4, PSSA3, VALE3, ITUB4, BBDC4)
2. Integrar resultados no Knowledge Engine (P9) para registro formal de estrategias negativas
3. Finalizar documentacao de relatorio final V7/PTS

### P24-25 (Validacao cientifica - CONCLUIDA):
- Walk-forward analise: executada (camp_pts_walkforward.py) — nenhuma estrategia robusta OOS
- Purging/Embargo: implementado em core/validation/
- Bootstrap em blocos: implementado em core/research/fator_validacao.py
- PSR/DSR: executado (camp_pts_turtle_statsig.py) — DSR 0,00%
- Correcao por multiplicas hipoteses: implementado em core/research/validacao_avancada.py

---

## 7. ARQUIVOS CRIADOS/MODIFICADOS

Novos:
- scripts/camp_pts_motor.py, camp_pts_custo.py, camp_pts_apm.py, camp_pts_optimizacao.py, camp_pts_hybrid.py, camp_pts_hybrid_c_20.py, camp_pts_turtle_oos.py, camp_pts_turtle_20.py, camp_pts_turtle_statsig.py, camp_pts_regime.py, camp_pts_por_acao.py, camp_pts_walkforward.py, camp_pts_20ativos_fast.py
- core/execution/gestor_posicao.py, core/macro/cdi.py, core/position/state.py
- tests/test_costos_deterministicos.py (10 testes P0)
- reports/research/PTS/* (14 relatorios)

Modificados:
- core/execution/engine.py (CDI integracao, taxa_cdi_diaria; lookup O(1) por timestamp)
- core/technical_engine/indicators.py (HMA, KAMA fixes)
- core/strategies/strategies.py (Supertrend OHLC, filtros, hibridos, adx OHLC, estrategias condicionadas ao regime)
- core/research/dados.py (_construir_sinal com high/low)
- scripts/camp_pts_triagem.py (CDI centralizado)
- scripts/camp_fba_cash.py (SGS 432 -> CDI SGS 12)
- scripts/camp_fba_bench.py (header: CDI disponivel)

Testes: 785 passam (4 PostgreSQL offline, esperado)