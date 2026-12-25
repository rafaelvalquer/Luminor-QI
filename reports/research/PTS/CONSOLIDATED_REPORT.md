# CONSOLIDATED_REPORT.md (PTS - Professional Trading Strategies Lab)

Periodo: 2021-2026 | Ativos: 5 (ITUB4, BBAS3, PETR4, VALE3, WEGE3) + 20 (todos)
CDI medio: ~0.043%/dia (~11.4% a.a.) | Custos: 0,3% corretagem + 0,3% emolumentos + 0,1% slippage por lado

---

## 1. RESUMO EXECUTIVO

Nenhuma estrategia simples, mediana ou hibridizada apresentou excedente consistente sobre CDI apos custos reais em ações brasileiras (2021-2026).

Resultado mais positivo: **hybrid_c +2,23%** (apenas 10 trades - nao estatisticamente significativo).
Resultado mais negativo: **reversao_media -99,9998%** (20 ativos).

Conclusao: o alfa bruto de algumas estrategias (turtle +14,44%, breakout +4,75% a 0% custo) e menor que os custos de transacao (~0,6% round-trip). **Custos matam todo alfa.**

---

## 2. CAMPANHAS EXECUTADAS

### CAMP-PTS-Triage (15 estrategias x 5 ativos, MotorExecucao)
| Estrategia | Retorno | Sharpe | MaxDD | Ordens | Custos |
|------------|---------|--------|-------|--------|--------|
| breakout | -12,06% | - | -16,92% | 176 | 168.5k |
| adx | -33,66% | - | -34,81% | 290 | 218.9k |
| turtle_trading | -26,88% | - | -32,06% | 506 | 383.5k |
| donchian_breakout | -35,06% | - | -38,75% | 370 | 276.4k |
| sma_cross_adx | -35,77% | - | -36,87% | 306 | 222.2k |
| median_cross | -36,57% | - | -40,13% | 430 | 331.2k |
| rsi | -44,13% | - | -46,70% | 506 | 322.1k |
| supertrend | -42,78% | - | -46,52% | 640 | 438.7k |
| pullback_ema21 | -49,44% | - | -50,57% | 354 | 260.1k |
| bollinger | -42,96% | - | -45,06% | 408 | 301.7k |
| sma_cross | -56,36% | - | -58,78% | 644 | 399.9k |
| ema_cross | -61,34% | - | -61,34% | 742 | 399.1k |
| macd | -61,19% | - | -62,73% | 996 | 524.4k |
| combinada | -68,93% | - | -69,71% | 728 | 395.2k |
| reversao_media | -67,57% | - | -68,34% | 854 | 445.0k |

### CAMP-PTS-Triage (15 estrategias x 20 ativos, backtest_causal)
Todas negativas: -71,8% a -99,9999999%. Nenhuma sobrevive aos custos.

### CAMP-PTS-Custo (Sensibilidade)
| Custo | breakout | turtle | donchian 55 |
|-------|----------|--------|-------------|
| 0% | +4,75% | +14,44% | -8,72% |
| 0,3% | -4,01% | -8,51% | -23,00% |
| 0,5% | -9,45% | -21,20% | -31,26% |
| 1,0% | -21,76% | -45,79% | -48,27% |

Ponto de equilibrio: breakout ~0,1%, turtle ~0,2%. Custos reais (0,6%) estao muito acima.

### CAMP-PTS-APM (Gestao de posicao)
- **sem_gestao** vence stop/alvo para a maioria (menos trades = menos custos)
- turtle sem_gestao: -5,61% (melhor resultado)
- Trailing ATR: piora resultados (-32% a -93%)
- Realizacao parcial: nao melhora (similar a stop_alvo)

### CAMP-PTS-Optimizacao (Grid search)
- turtle 55/10: -3,53% (melhor, 300 trades)
- turtle 20/10: -5,61% (original)
- donchian 55: -12,99% (76 trades)
- Padrão: menos trades = menos negativo, mas ainda negativo

### CAMP-PTS-Hybrid (Estrategias hibridas)
| Estrategia | Retorno | Ordens | Observacao |
|------------|---------|--------|------------|
| hybrid_c (Mediana + inclinacao) | **+2,23%** | 10 | Primeiro positivo, mas pouquíssimos trades |
| hybrid_a (EMA9/21+EMA200+ADX) | -3,33% | 10 | Poucos trades |
| hybrid_b (Supertrend+volume) | -12,69% | 190 | Muito negativo |

---

## 3. PRINCIPAIS DESCOBERTAS

1. **Custos de transacao sao o fator limitante**: alfa bruto positivo existe (turtle +14,44% a 0% custo) mas e menor que custos (~0,6% round-trip).

2. **Menos trades = melhor**: estrategias com menor frequencia (donchian 55: 76 trades, turtle 55/10: 300 trades) perdem menos.

3. **Stop/alvo nao ajuda**: gera mais trades e mais custos. "sem_gestao" (apenas saida por sinal) frequentemente supera stop/alvo.

4. **Trailing ATR piora**: aumenta frequencia de saida e custos.

5. **Realizacao parcial nao melhora**: resultados similares a stop_alvo fixo.

6. **Filtros ajudam parcialmente**: sma_cross_adx (-35,77%) melhor que sma_cross (-56,36%), mas ainda negativo.

7. **Hybrid_c e promissor mas nao significativo**: +2,23% com apenas 10 trades. Precisa validacao em mais periodos e ativos.

---

## 4. RELATORIOS GERADOS

- reports/research/PTS/PTS_STATUS.md
- reports/research/PTS/INDICATOR_AUDIT.md
- reports/research/PTS/SUPERTREND_AUDIT.md
- reports/research/PTS/pts_triagem_5ativos_2021_2026.json
- reports/research/PTS/pts_triagem_20ativos_2021_2026.json
- reports/research/PTS/pts_motor_5ativos_2021_2026.json
- reports/research/PTS/pts_custo_sensibilidade.json
- reports/research/PTS/pts_apm_gestao.json
- reports/research/PTS/pts_optimizacao.json
- reports/research/PTS/pts_hybrid.json

---

## 5. PRÓXIMOS PASSOS VIÁVEIS

### Imediatos (alta prioridade):
1. Validar hybrid_c em periodos adicionais (2008-2009, 2020, 2025-2026)
2. Executar hybrid_c em 20 ativos
3. Teste de significacao estatistica (DSR, PBO, bootstrap)
4. Analisar se hybrid_c e robusto ou sorte (10 trades e muito pouco)

### P24-25 (Validacao cientifica):
- Walk-forward analise
- Purging/Embargo
- Bootstrap em blocos
- PSR/DSR
- Correcao por multiplicas hipoteses

### P5-21 (Regime):
- Estrategias condicionadas ao regime macro
- Caixa remunerado quando nao houver vantagem estatistica

---

## 6. ARQUIVOS CRIADOS/MODIFICADOS NESTA SESSAO

Novos:
- scripts/camp_pts_motor.py (MotorExecucao campaign)
- scripts/camp_pts_custo.py (Cost sensitivity)
- scripts/camp_pts_apm.py (Position management)
- scripts/camp_pts_optimizacao.py (Grid search)
- scripts/camp_pts_hybrid.py (Hybrid strategies)
- core/execution/gestor_posicao.py (APM gestor)
- core/macro/cdi.py (CDI centralizado)
- core/position/state.py (Estado de posicao)
- tests/test_costos_deterministicos.py (10 testes P0)
- reports/research/PTS/* (10 relatorios)

Modificados:
- core/technical_engine/indicators.py (HMA, KAMA fixes)
- core/strategies/strategies.py (Supertrend OHLC, filtros, hibridos)
- core/research/dados.py (_construir_sinal com high/low)
- scripts/camp_pts_triagem.py (CDI centralizado)

Testes: 785 passam (4 PostgreSQL offline, esperado)
Commits: 12 pushes para origin/main nesta sessao