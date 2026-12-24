# QDL-V6.2 — Reexecução com dados ajustados e motor corrigido

Gerado em: 2026-12-24T08:10:28.016858  
Motor: 5.1.0  
Commit: 5d9b18df5a16
Ativos: ITUB4, BBAS3, PETR4, VALE3, WEGE3, BBSE3, LEVE3, EGIE3, BBDC4, SAPR4
Períodos: 2008-2009, 2020, 2025-2026

## Resumo por estratégia

| Estratégia | Execuções | Média retorno | Períodos positivos | Classificação |
|-----------|----------|---------------|---------------------|---------------|
| H-26-volume-real | 27 | -0.0016 | 12 | DESCARTADA |
| v6_exp_01_reversao_robusta | 27 | -0.0162 | 5 | DESCARTADA |
| v6_exp_02_momentum_risco | 27 | -0.0164 | 8 | DESCARTADA |
| v6_exp_03_reversao_adaptativa | 27 | -0.0111 | 8 | DESCARTADA |
| v6_exp_04_equilibrio_dinamico | 27 | -0.0281 | 2 | DESCARTADA |
| v6_exp_05_processo_estocastico | 27 | +0.0034 | 9 | EXPLORATÓRIA |
| v6_exp_06_probabilidade_condicional | 27 | -0.0495 | 2 | DESCARTADA |
| v6_exp_07_pares_estatisticos | 27 | +0.0000 | 0 | INCONCLUSIVA |
| v6_exp_08_forca_relativa_setorial | 27 | +0.0000 | 0 | INCONCLUSIVA |
| v6_exp_09_volatilidade_dinamica | 27 | -0.0020 | 1 | DESCARTADA |
| v6_exp_10_regimes_mercado | 27 | -0.1252 | 0 | DESCARTADA |
| v6_exp_11_regressao_probabilistica | 27 | +0.0000 | 0 | DESCARTADA |
| v6_exp_13_expressao_simbolica | 27 | -0.0433 | 2 | DESCARTADA |
| v6_exp_14_hibrido_garch_momentum | 27 | -0.0043 | 14 | DESCARTADA |
| v6_exp_14_hibrido_kalman_reversao | 27 | -0.0281 | 2 | DESCARTADA |
| v6_exp_15_adaptativo_nao_operar | 27 | -0.0025 | 11 | DESCARTADA |

## Classificações

| Classificação | Quantidade |
|-------------|-----------|
| DESCARTADA | 282 |
| INCONCLUSIVA | 66 |
| SEM OPERAÇÕES | 55 |
| EXPLORATÓRIA | 29 |

## Observações

- Dados ajustados retroativamente para desdobramentos detectados (ver DATA_INTEGRITY_REPORT).
- Motor com execução em abertura, sem alavancagem, caixa não negativo, stop/alvo com motivo.
- B&H via MotorExecucao (100% exposição, sem stop/alvo), com exposição/turnover.
- H-26 usa volume_financeiro (voltot) real, não proxy.
- Estratégias 07/08 INCONCLUSIVAS (requerem par/referência/setor).
- Proventos não estão no COTAHIST CSV: séries de preço (sem proventos), documentado.
