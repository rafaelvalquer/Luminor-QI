# DEPENDENCY_MATRIX.md — Matriz de Dependências

| Fase/Módulo | Depende de | Fornece para |
|------------|-----------|--------------|
| P0 Fundação | — | P1 |
| P1 Market Data / Corporate Actions | P0 | P2, P3, Data Ingestion |
| P2 Historical Replay | P1 | P3, P4, P7 |
| P3 Technical Analysis | P1, P2 | P4, P5, P8 |
| P4/P5 Backtest & Discovery | P1, P2, P3 | P6, P7, P8 |
| P8 Statistical Validation | P3, P4/P5 | P9, P10 |
| Data Ingestion (A3) | P0 | P1, P2, P4 (dados reais) |
| P9 Knowledge Engine | P8 | P10 |
| P10 Probability Engine | P8, P9 | P11 |
| P11 Portfolio Optimizer | P10 | P13, P15 |
| P12 Live Market Data | P1, P3 | P13 |
| P13 Live Intelligence | P11, P12 | P14, P15 |
| P14 Stock Intelligence | P13 | P15 |
| P15 Paper Trading | P11, P13, P14 | P16 |
| P16 Continuous Learning | P15 | P17 |
| P17 Frontend | P13–P16 | Usuário |
| P18 Security | P17 | P19 |
| P19 Benchmark | P18 | Entrega final |

Notas:
- Data Ingestion pode ser iniciada em paralelo (A3) com P1/P2.
- Market Regime (A5) pode iniciar com dados sintéticos enquanto P3 evolui.
- Nenhum merge direto para main; integração via integration/multi-agent.