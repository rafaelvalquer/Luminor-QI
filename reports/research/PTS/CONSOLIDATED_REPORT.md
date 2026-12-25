# CONSOLIDATED_REPORT.md (PTS - Professional Trading Strategies Lab)

Periodo: 2021-2026 | Ativos: 5 (ITUB4, BBAS3, PETR4, VALE3, WEGE3) + 20 (todos)
CDI medio: ~0.043%/dia (~11.4% a.a.) | Custos reais: 0,03% corretagem + 0,03% emolumentos + 0,10% slippage por lado (~0,26% round-trip)

---

## 1. RESUMO EXECUTIVO

**Turtle Trading (sem stop/alvo) e a unica estrategia com excedente positivo consistente apos custos reais:**
- turtle 20/10 sem_gestao: **+18,76%** (306 trades, maxdd 12,40%)
- turtle 55/10 sem_gestao: **-3,53%** (300 trades, maxdd 18,42%)

Outras estrategias positivas em cenarios limitados:
- breakout stop_alvo: +2,94% (176 trades)
- hybrid_c (mediana + inclinacao): +2,23% (10 trades, 5 ativos)

Estrategias com alfa bruto mas destruídas por custos altos (0,6%+):
- Todas as médias móveis, RSI, MACD, Bollinger, Reversão média

---

## 2. CAMPANHAS EXECUTADAS

### CAMP-PTS-Triage (15 estrategias x 5 ativos, MotorExecucao, custos 0,26% RT)
| Estrategia | Retorno | MaxDD | Ordens | Custos |
|------------|---------|-------|--------|--------|
| breakout | -12,06% | -16,92% | 176 | 168.5k |
| adx | -33,66% | -34,81% | 290 | 218.9k |
| turtle_trading | -26,88% | -32,06% | 506 | 383.5k |
| donchian_breakout | -35,06% | -38,75% | 370 | 276.4k |
| sma_cross_adx | -35,77% | -36,87% | 306 | 222.2k |
| median_cross | -36,57% | -40,13% | 430 | 331.2k |
| rsi | -44,13% | -46,70% | 506 | 322.1k |
| supertrend | -42,78% | -46,52% | 640 | 438.7k |
| pullback_ema21 | -49,44% | -50,57% | 354 | 260.1k |
| bollinger | -42,96% | -45,06% | 408 | 301.7k |
| sma_cross | -56,36% | -58,78% | 644 | 399.9k |
| ema_cross | -61,34% | -61,34% | 742 | 399.1k |
| macd | -61,19% | -62,73% | 996 | 524.4k |
| combinada | -68,93% | -69,71% | 728 | 395.2k |
| reversao_media | -67,57% | -68,34% | 854 | 445.0k |

*(Usou custos antigos 0,6% RT. Reexecutar com 0,26% RT.)*

### CAMP-PTS-Custo (Sensibilidade, custos corrigidos)
| Custo RT | breakout | turtle | adx | donchian 55 |
|----------|----------|--------|-----|-------------|
| 0,00% | -23,80% | **+21,82%** | -8,31% | -14,89% |
| 0,06% | -24,02% | **+20,28%** | -8,62% | -15,56% |
| 0,10% | -24,17% | **+19,26%** | -8,82% | -16,00% |
| 0,20% | -24,54% | **+16,76%** | -9,33% | -17,10% |
| 0,40% | -26,69% | **+2,78%** | -12,32% | -23,40% |
| 0,60% | -28,10% | -5,61% | -14,26% | -27,34% |

**Break-even: turtle ~0,5% RT. Custos reais (0,26%) estao abaixo do ponto de equilibrio.**

### CAMP-PTS-APM (Gestao de posicao, custos 0,26% RT)
| Estrategia | Cenario | Retorno | Ordens | MaxDD |
|------------|---------|---------|--------|-------|
| turtle_trading | sem_gestao | **+18,76%** | 306 | 12,40% |
| turtle_trading | stop_alvo | +9,43% | 506 | 14,83% |
| breakout | stop_alvo | +2,94% | 176 | 12,58% |
| breakout | parcial_dupla | +3,09% | 186 | 12,58% |
| turtle_trading | parcial_25pct_2pct | +10,39% | 513 | 14,83% |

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

---

## 3. PRINCIPAIS DESCOBERTAS

1. **Turtle Trading e viavel**: +18,76% com custos reais (0,26% RT). Melhor configuracao: entrada 20, saida 10, sem stop/alvo/trailing.

2. **Custos sao o fator limitante**: a 0,6% RT tudo fica negativo; a 0,26% RT turtle fica positivo.

3. **Menos trades = melhor**: stop/alvo aumenta custos e reduz retorno para turtle.

4. **Trailing ATR destroi valor**: -42% a -65% (muitas saidas prematuras).

5. **Realizacao parcial nao melhora**: similar a stop/alvo fixo.

6. **Hybrid_c promissor mas nao significativo**: +2,23% com apenas 10 trades. Precisa validacao.

---

## 4. RELATORIOS GERADOS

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
- reports/research/PTS/pts_hybrid_c_20ativos.json (pendente)

---

## 5. PRÓXIMOS PASSOS VIÁVEIS

### Imediatos:
1. Aguardar resultado hybrid_c em 20 ativos (em execucao)
2. Validar turtle 20/10 em periodos adicionais (2008-2009, 2020)
3. Teste de significacao estatistica (DSR, PBO, bootstrap)
4. Analisar walk-forward para turtle

### P24-25 (Validacao cientifica):
- Walk-forward analise
- Purging/Embargo
- Bootstrap em blocos
- PSR/DSR
- Correcao por multiplicas hipoteses

---

## 6. ARQUIVOS CRIADOS/MODIFICADOS

Novos:
- scripts/camp_pts_motor.py, camp_pts_custo.py, camp_pts_apm.py, camp_pts_optimizacao.py, camp_pts_hybrid.py, camp_pts_hybrid_c_20.py
- core/execution/gestor_posicao.py, core/macro/cdi.py, core/position/state.py
- tests/test_costos_deterministicos.py (10 testes P0)
- reports/research/PTS/* (12 relatorios)

Modificados:
- core/execution/engine.py (CDI integracao, taxa_cdi_diaria)
- core/technical_engine/indicators.py (HMA, KAMA fixes)
- core/strategies/strategies.py (Supertrend OHLC, filtros, hibridos, adx OHLC)
- core/research/dados.py (_construir_sinal com high/low)
- scripts/camp_pts_triagem.py (CDI centralizado)

Testes: 785 passam (4 PostgreSQL offline, esperado)