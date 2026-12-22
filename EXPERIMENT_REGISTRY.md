# EXPERIMENT_REGISTRY.md — Registro de Experimentos

## Lista de Experimentos (EXP-001 a EXP-072)

| ID | Nome | Fase | Status | Decisão | Data |
|----|------|------|--------|---------|------|
| EXP-001 | Aquisição de dados | P1 | Pendente | — | — |
| EXP-002 | Normalização | P1 | Pendente | — | — |
| EXP-003 | Integridade histórica | P1 | Pendente | — | — |
| EXP-004 | Point-in-Time | P1 | Pendente | — | — |
| EXP-005 | Eventos corporativos | P1 | Pendente | — | — |
| EXP-006 | Data Quality | P1 | Pendente | — | — |
| EXP-007 | Historical Replay | P2 | Pendente | — | — |
| EXP-008 | Integridade temporal | P2 | Pendente | — | — |
| EXP-009 | Reprodução determinística | P2 | Pendente | — | — |
| EXP-010 | Indicadores | P3 | Pendente | — | — |
| EXP-011 | Padrões | P3 | Pendente | — | — |
| EXP-012 | Performance | P3 | Pendente | — | — |
| EXP-013 | Identificação de regimes | P4 | Pendente | — | — |
| EXP-014 | Transições | P4 | Pendente | — | — |
| EXP-015 | Robustez da classificação | P4 | Pendente | — | — |
| EXP-016 | Baselines | P5 | Pendente | — | — |
| EXP-017 | Combinações | P5 | Pendente | — | — |
| EXP-018 | Algoritmos evolutivos | P5 | Pendente | — | — |
| EXP-019 | Otimização bayesiana | P5 | Pendente | — | — |
| EXP-020 | Eliminação progressiva | P5 | Pendente | — | — |
| EXP-021 | Ensemble | P5 | Pendente | — | — |
| EXP-022 | Estratégias globais | P6 | Pendente | — | — |
| EXP-023 | Estratégias setoriais | P6 | Pendente | — | — |
| EXP-024 | Estratégias individuais | P6 | Pendente | — | — |
| EXP-025 | Estratégias contextuais | P6 | Pendente | — | — |
| EXP-026 | Backtest | P7 | Pendente | — | — |
| EXP-027 | Execução | P7 | Pendente | — | — |
| EXP-028 | Custos | P7 | Pendente | — | — |
| EXP-029 | Reconciliação financeira | P7 | Pendente | — | — |
| EXP-030 | Walk-Forward | P8 | Pendente | — | — |
| EXP-031 | OOS | P8 | Pendente | — | — |
| EXP-032 | Deflated Sharpe | P8 | Pendente | — | — |
| EXP-033 | PBO | P8 | Pendente | — | — |
| EXP-034 | Monte Carlo | P8 | Pendente | — | — |
| EXP-035 | Robustez | P8 | Pendente | — | — |
| EXP-036 | Strategy Registry | P9 | Pendente | — | — |
| EXP-037 | Knowledge Database | P9 | Pendente | — | — |
| EXP-038 | Versionamento | P9 | Pendente | — | — |
| EXP-039 | Modelos probabilísticos | P10 | Pendente | — | — |
| EXP-040 | Calibração | P10 | Pendente | — | — |
| EXP-041 | Comparação | P10 | Pendente | — | — |
| EXP-042 | Otimização | P11 | Pendente | — | — |
| EXP-043 | Correlação | P11 | Pendente | — | — |
| EXP-044 | Risco agregado | P11 | Pendente | — | — |
| EXP-045 | Alocação | P11 | Pendente | — | — |
| EXP-046 | Provedores | P12 | Pendente | — | — |
| EXP-047 | Ingestão | P12 | Pendente | — | — |
| EXP-048 | Market State | P12 | Pendente | — | — |
| EXP-049 | Atualização incremental | P12 | Pendente | — | — |
| EXP-050 | Reconexão e integridade | P12 | Pendente | — | — |
| EXP-051 | Stock Scanner | P13 | Pendente | — | — |
| EXP-052 | Ranking | P13 | Pendente | — | — |
| EXP-053 | Classificação | P13 | Pendente | — | — |
| EXP-054 | Alertas | P13 | Pendente | — | — |
| EXP-055 | Latência | P13 | Pendente | — | — |
| EXP-056 | Stock Intelligence | P14 | Pendente | — | — |
| EXP-057 | Explicabilidade | P14 | Pendente | — | — |
| EXP-058 | Comparação de ativos | P14 | Pendente | — | — |
| EXP-059 | Paper Trading | P15 | Pendente | — | — |
| EXP-060 | Champion-Challenger | P15 | Pendente | — | — |
| EXP-061 | Comparação histórica e real | P15 | Pendente | — | — |
| EXP-062 | Strategy Health | P16 | Testado | core/strategy_monitor (avaliar_saude, detectar_deterioracao) | 2026-12-22 |
| EXP-063 | Deterioração | P16 | Testado | detecção com guardrails estatísticos (bootstrap/PSR/PBO) | 2026-12-22 |
| EXP-064 | Reavaliação | P16 | Testado | DecisoesMonitor (promoção/rejeição/rollback) | 2026-12-22 |
| EXP-065 | Seleção automática controlada | P16 | Implementado | Propor champion com aprovação humana (não auto-promove) | 2026-12-22 |
| EXP-066 | Baseline | P19 | Pendente | — | — |
| EXP-067 | Vetorização | P19 | Pendente | — | — |
| EXP-068 | Paralelismo | P19 | Pendente | — | — |
| EXP-069 | Numba | P19 | Pendente | — | — |
| EXP-070 | Rust | P19 | Pendente | — | — |
| EXP-071 | Memória | P19 | Pendente | — | — |
| EXP-072 | Benchmark integrado | P19 | Pendente | — | — |

## Estrutura de Cada Experimento

```
experiments/EXP-NNN/
├── hypothesis.md      # Hipótese a ser testada
├── objective.md       # Objetivo do experimento
├── baseline.md        # Baseline para comparação
├── dataset.md         # Dataset utilizado (períodos, ativos, fontes)
├── methodology.md     # Metodologia detalhada
├── code/              # Código do experimento
├── config/            # Configurações e parâmetros
├── results/           # Resultados brutos e processados
├── comparison.md      # Comparação com baseline
├── statistical_analysis.md  # Análise estatística (testes de significância, etc.)
├── conclusion.md      # Conclusão
├── decision.md        # Decisão: Aprovado / Reprovado / Inconclusivo / Requer nova pesquisa
└── next_hypothesis.md # Próxima hipótese derivada
```

## Regras

- Nunca apagar experimentos reprovados.
- Eles fazem parte do conhecimento acumulado.
- Toda decisão deve ser justificada com evidências.
- Experimentos devem ser reproduzíveis.
- Registrar dados, versões, períodos e configurações usados.

## Experimentos de coleta real — B3 COTAHIST 2025 (Etapa A)

| ID | Nome | Fase | Status | Evidência | Data |
|----|------|------|--------|-----------|------|
| EXP-001R | Aquisição COTAHIST_A2025.ZIP | P1 | Executado | HTTP 200, 89,056,788 B, SHA-256 6cc0ad851c8f605c…, ZIP/CRC OK, 1 membro | 2026-12-22 |
| EXP-002R | Normalização 2025 | P1 | Executado | 3,174,698 parseados → 3,157,935 Parquet (16,763 dedup), 0 quarentena | 2026-12-22 |
| EXP-003R | Integridade 2025 | P1 | Executado | Cross-check cru↔parquet OK (preult/voltot) | 2026-12-22 |
| EXP-006R | Data Quality 2025 | P1 | Executado | 3,157,935 regs / 247,484 ativos / 0 erros / 0 sinteticos / 0 quarentena | 2026-12-22 |

Restrição verificada: a página oficial B3 declara coleta automatizada vedada; os
endereços diretos SerHist responderam HTTP 200/zip para 2025. Downloads de outros
anos: a aguardar (verificar disponibilidade/autorização por ano; não contornar bloqueios).

| EXP-REAL-ITUB4-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=982129.30 lucro=-17870.70 MDD=2.21% ops=8 | 2026-12-22 |

| EXP-REAL-ITUB4-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=982129.30 lucro=-17870.70 MDD=2.21% ops=8 | 2026-12-22 |

| EXP-REAL-BBAS3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=980340.94 lucro=-19659.06 MDD=2.51% ops=8 | 2026-12-22 |

| EXP-REAL-PETR4-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=966617.23 lucro=-33382.77 MDD=3.80% ops=6 | 2026-12-22 |

| EXP-REAL-VALE3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=1001704.92 lucro=1704.92 MDD=3.04% ops=9 | 2026-12-22 |

| EXP-REAL-WEGE3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=980121.78 lucro=-19878.22 MDD=3.51% ops=7 | 2026-12-22 |

| EXP-REAL-VALE3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=1001704.92 lucro=1704.92 MDD=3.04% ops=9 | 2026-12-22 |

| EXP-REAL-BBAS3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=980340.94 lucro=-19659.06 MDD=2.51% ops=8 | 2026-12-22 |

| EXP-REAL-PETR4-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=966617.23 lucro=-33382.77 MDD=3.80% ops=6 | 2026-12-22 |

| EXP-REAL-WEGE3-2025 | SMA 10/30 | P4/P5 | Executado (real) | capital_final=980121.78 lucro=-19878.22 MDD=3.51% ops=7 | 2026-12-22 |

| EXP-REAL-ITUB4-2025 | SMA 10/30 | P4/P5 | Executado (real, à vista) | capital_final=982129.30 lucro=-17870.70 MDD=2.21% ops=8 rec=True | 2026-12-22 |

| EXP-REAL-BBAS3-2025 | SMA 10/30 | P4/P5 | Executado (real, à vista) | capital_final=980340.94 lucro=-19659.06 MDD=2.51% ops=8 rec=True | 2026-12-22 |

| EXP-REAL-PETR4-2025 | SMA 10/30 | P4/P5 | Executado (real, à vista) | capital_final=966617.23 lucro=-33382.77 MDD=3.80% ops=6 rec=True | 2026-12-22 |

| EXP-REAL-VALE3-2025 | SMA 10/30 | P4/P5 | Executado (real, à vista) | capital_final=1001704.92 lucro=1704.92 MDD=3.04% ops=9 rec=True | 2026-12-22 |

| EXP-REAL-WEGE3-2025 | SMA 10/30 | P4/P5 | Executado (real, à vista) | capital_final=980121.78 lucro=-19878.22 MDD=3.51% ops=7 rec=True | 2026-12-22 |

| EXP-REAL-ITUB4-2018 | sma_cross (MotorExecucao, walk-forward Optuna) | P4/P5 | Executado (real, à vista) | capital_final=973718.52 lucro=-26281.48 MDD=3.86% ops=2 rec=True | 2026-12-22 |

| EXP-REAL-ITUB4-2018-2025 | momentum_limiares (MotorExecucao, walk-forward Optuna, 27 janelas) | P4/P5 | Executado (real, à vista) | capital_final≈985728 lucro≈-14272 MDD=7.10% ops=2 rec=True sharpe_teste=0.42 | 2026-12-22 |
