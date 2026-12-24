# Campanha QDL-F — Inteligência Adaptativa (V6.1)

Gerado em: 2026-12-24T04:27:10.247205
Períodos: 2008-2009, 2020, 2025-2026
Ativos: ITUB4, PETR4, VALE3, WEGE3

## Estratégias adaptativas

| Nome | Componentes | Expectativa mín. | Confiança mín. | Temperatura |
|------|-------------|------------------|----------------|-------------|
| adapt_01_3_comp | reversao_robusta, momento_risco, reversao_adaptativa | 0.0 | 0.5 | 1.0 |
| adapt_02_2_comp_conserv | reversao_robusta, adaptativo | 0.05 | 0.7 | 1.5 |
| adapt_03_4_comp_completa | reversao_robusta, momento_risco, reversao_adaptativa, adaptativo | 0.02 | 0.6 | 2.0 |

## Resultado por ativo

| Ativo | Tipo | Período | Retorno | Sharpe | Ops | MDD | Buy&Hold | vs B&H |
|-------|------|--------|---------|--------|-----|-----|----------|--------|
| ITUB4 | reversao_robusta (comp) | 2008-2009 | 0.0091 | 0.79 | 12 | 0.0115 | 0.2884 | abaixo |
| ITUB4 | reversao_robusta (comp) | 2020 | -0.0335 | -1.06 | 8 | 0.0471 | -0.1683 | SUPERA |
| ITUB4 | reversao_robusta (comp) | 2025-2026 | -0.0250 | -0.69 | 36 | 0.0473 | 0.2813 | abaixo |
| ITUB4 | momento_risco (comp) | 2008-2009 | -0.0115 | -0.62 | 12 | 0.0248 | 0.2884 | abaixo |
| ITUB4 | momento_risco (comp) | 2020 | -0.0014 | -0.08 | 28 | 0.0391 | -0.1683 | SUPERA |
| ITUB4 | momento_risco (comp) | 2025-2026 | -0.0308 | -0.64 | 38 | 0.0366 | 0.2813 | abaixo |
| ITUB4 | reversao_adaptativa (comp) | 2008-2009 | 0.0044 | 0.99 | 6 | 0.0037 | 0.2884 | abaixo |
| ITUB4 | reversao_adaptativa (comp) | 2020 | -0.0513 | -1.84 | 12 | 0.0534 | -0.1683 | SUPERA |
| ITUB4 | reversao_adaptativa (comp) | 2025-2026 | 0.0024 | 0.09 | 18 | 0.0127 | 0.2813 | abaixo |
| ITUB4 | adaptativo (comp) | 2008-2009 | -0.0057 | -0.45 | 6 | 0.0160 | 0.2884 | abaixo |
| ITUB4 | adaptativo (comp) | 2020 | 0.0202 | 0.73 | 18 | 0.0208 | -0.1683 | SUPERA |
| ITUB4 | adaptativo (comp) | 2025-2026 | 0.0013 | 0.04 | 30 | 0.0179 | 0.2813 | abaixo |
| ITUB4 | adapt_01_3_comp (adaptativa) | 2008-2009 | -0.0128 | -0.73 | 14 | 0.0243 | 0.2884 | abaixo |
| ITUB4 | adapt_01_3_comp (adaptativa) | 2020 | -0.0138 | -0.50 | 34 | 0.0457 | -0.1683 | SUPERA |
| ITUB4 | adapt_01_3_comp (adaptativa) | 2025-2026 | -0.0524 | -1.20 | 68 | 0.0621 | 0.2813 | abaixo |
| ITUB4 | adapt_02_2_comp_conserv (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2884 | abaixo |
| ITUB4 | adapt_02_2_comp_conserv (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1683 | SUPERA |
| ITUB4 | adapt_02_2_comp_conserv (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2813 | abaixo |
| ITUB4 | adapt_03_4_comp_completa (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2884 | abaixo |
| ITUB4 | adapt_03_4_comp_completa (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1683 | SUPERA |
| ITUB4 | adapt_03_4_comp_completa (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2813 | abaixo |
| PETR4 | reversao_robusta (comp) | 2008-2009 | -0.0421 | -0.76 | 36 | 0.0593 | -0.5783 | SUPERA |
| PETR4 | reversao_robusta (comp) | 2020 | -0.0502 | -1.40 | 16 | 0.0585 | -0.0769 | SUPERA |
| PETR4 | reversao_robusta (comp) | 2025-2026 | -0.0413 | -1.05 | 24 | 0.0487 | 0.1305 | abaixo |
| PETR4 | momento_risco (comp) | 2008-2009 | -0.0780 | -0.86 | 48 | 0.1075 | -0.5783 | SUPERA |
| PETR4 | momento_risco (comp) | 2020 | 0.0196 | 0.63 | 26 | 0.0321 | -0.0769 | SUPERA |
| PETR4 | momento_risco (comp) | 2025-2026 | 0.0000 | 0.01 | 30 | 0.0400 | 0.1305 | abaixo |
| PETR4 | reversao_adaptativa (comp) | 2008-2009 | -0.0070 | -0.18 | 18 | 0.0167 | -0.5783 | SUPERA |
| PETR4 | reversao_adaptativa (comp) | 2020 | -0.0048 | -0.23 | 8 | 0.0138 | -0.0769 | SUPERA |
| PETR4 | reversao_adaptativa (comp) | 2025-2026 | -0.0274 | -1.22 | 6 | 0.0364 | 0.1305 | abaixo |
| PETR4 | adaptativo (comp) | 2008-2009 | -0.0577 | -0.67 | 22 | 0.0754 | -0.5783 | SUPERA |
| PETR4 | adaptativo (comp) | 2020 | 0.0389 | 1.62 | 10 | 0.0096 | -0.0769 | SUPERA |
| PETR4 | adaptativo (comp) | 2025-2026 | 0.0233 | 0.46 | 24 | 0.0453 | 0.1305 | abaixo |
| PETR4 | adapt_01_3_comp (adaptativa) | 2008-2009 | -0.0936 | -1.04 | 52 | 0.1117 | -0.5783 | SUPERA |
| PETR4 | adapt_01_3_comp (adaptativa) | 2020 | 0.0280 | 0.87 | 24 | 0.0293 | -0.0769 | SUPERA |
| PETR4 | adapt_01_3_comp (adaptativa) | 2025-2026 | -0.0106 | -0.20 | 36 | 0.0479 | 0.1305 | abaixo |
| PETR4 | adapt_02_2_comp_conserv (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.5783 | SUPERA |
| PETR4 | adapt_02_2_comp_conserv (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0769 | SUPERA |
| PETR4 | adapt_02_2_comp_conserv (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.1305 | abaixo |
| PETR4 | adapt_03_4_comp_completa (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.5783 | SUPERA |
| PETR4 | adapt_03_4_comp_completa (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0769 | SUPERA |
| PETR4 | adapt_03_4_comp_completa (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.1305 | abaixo |
| VALE3 | reversao_robusta (comp) | 2008-2009 | 0.0631 | 0.99 | 36 | 0.0249 | -0.1451 | SUPERA |
| VALE3 | reversao_robusta (comp) | 2020 | 0.0101 | 0.31 | 14 | 0.0298 | 0.6096 | abaixo |
| VALE3 | reversao_robusta (comp) | 2025-2026 | -0.0341 | -0.90 | 34 | 0.0519 | 0.0276 | abaixo |
| VALE3 | momento_risco (comp) | 2008-2009 | -0.0305 | -0.41 | 40 | 0.0718 | -0.1451 | SUPERA |
| VALE3 | momento_risco (comp) | 2020 | 0.0509 | 1.71 | 22 | 0.0178 | 0.6096 | abaixo |
| VALE3 | momento_risco (comp) | 2025-2026 | -0.0023 | -0.04 | 28 | 0.0441 | 0.0276 | abaixo |
| VALE3 | reversao_adaptativa (comp) | 2008-2009 | -0.0204 | -0.25 | 14 | 0.0837 | -0.1451 | SUPERA |
| VALE3 | reversao_adaptativa (comp) | 2020 | 0.0184 | 0.61 | 16 | 0.0265 | 0.6096 | abaixo |
| VALE3 | reversao_adaptativa (comp) | 2025-2026 | 0.0050 | 0.58 | 18 | 0.0044 | 0.0276 | abaixo |
| VALE3 | adaptativo (comp) | 2008-2009 | 0.0056 | 0.11 | 28 | 0.0344 | -0.1451 | SUPERA |
| VALE3 | adaptativo (comp) | 2020 | 0.0129 | 0.50 | 18 | 0.0283 | 0.6096 | abaixo |
| VALE3 | adaptativo (comp) | 2025-2026 | -0.0499 | -1.30 | 36 | 0.0547 | 0.0276 | abaixo |
| VALE3 | adapt_01_3_comp (adaptativa) | 2008-2009 | -0.0439 | -0.61 | 44 | 0.0797 | -0.1451 | SUPERA |
| VALE3 | adapt_01_3_comp (adaptativa) | 2020 | 0.0567 | 1.49 | 28 | 0.0160 | 0.6096 | abaixo |
| VALE3 | adapt_01_3_comp (adaptativa) | 2025-2026 | -0.0251 | -0.62 | 44 | 0.0409 | 0.0276 | abaixo |
| VALE3 | adapt_02_2_comp_conserv (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1451 | SUPERA |
| VALE3 | adapt_02_2_comp_conserv (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 0.6096 | abaixo |
| VALE3 | adapt_02_2_comp_conserv (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.0276 | abaixo |
| VALE3 | adapt_03_4_comp_completa (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1451 | SUPERA |
| VALE3 | adapt_03_4_comp_completa (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 0.6096 | abaixo |
| VALE3 | adapt_03_4_comp_completa (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.0276 | abaixo |
| WEGE3 | reversao_robusta (comp) | 2008-2009 | -0.0041 | -0.03 | 36 | 0.0697 | -0.2640 | SUPERA |
| WEGE3 | reversao_robusta (comp) | 2020 | 0.0777 | 1.62 | 22 | 0.0375 | 1.1493 | abaixo |
| WEGE3 | reversao_robusta (comp) | 2025-2026 | -0.0270 | -0.76 | 26 | 0.0397 | -0.0964 | SUPERA |
| WEGE3 | momento_risco (comp) | 2008-2009 | -0.0351 | -0.65 | 40 | 0.0545 | -0.2640 | SUPERA |
| WEGE3 | momento_risco (comp) | 2020 | 0.0667 | 1.33 | 18 | 0.0433 | 1.1493 | abaixo |
| WEGE3 | momento_risco (comp) | 2025-2026 | -0.0540 | -1.27 | 36 | 0.0540 | -0.0964 | SUPERA |
| WEGE3 | reversao_adaptativa (comp) | 2008-2009 | 0.0255 | 0.33 | 16 | 0.0463 | -0.2640 | SUPERA |
| WEGE3 | reversao_adaptativa (comp) | 2020 | -0.0426 | -1.24 | 12 | 0.0455 | 1.1493 | abaixo |
| WEGE3 | reversao_adaptativa (comp) | 2025-2026 | -0.0131 | -0.30 | 16 | 0.0289 | -0.0964 | SUPERA |
| WEGE3 | adaptativo (comp) | 2008-2009 | -0.0252 | -0.32 | 26 | 0.0687 | -0.2640 | SUPERA |
| WEGE3 | adaptativo (comp) | 2020 | 0.1104 | 1.71 | 8 | 0.0659 | 1.1493 | abaixo |
| WEGE3 | adaptativo (comp) | 2025-2026 | -0.0121 | -0.28 | 28 | 0.0280 | -0.0964 | SUPERA |
| WEGE3 | adapt_01_3_comp (adaptativa) | 2008-2009 | -0.0583 | -1.06 | 56 | 0.0771 | -0.2640 | SUPERA |
| WEGE3 | adapt_01_3_comp (adaptativa) | 2020 | 0.0566 | 1.17 | 22 | 0.0516 | 1.1493 | abaixo |
| WEGE3 | adapt_01_3_comp (adaptativa) | 2025-2026 | -0.0682 | -1.63 | 42 | 0.0682 | -0.0964 | SUPERA |
| WEGE3 | adapt_02_2_comp_conserv (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.2640 | SUPERA |
| WEGE3 | adapt_02_2_comp_conserv (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 1.1493 | abaixo |
| WEGE3 | adapt_02_2_comp_conserv (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0964 | SUPERA |
| WEGE3 | adapt_03_4_comp_completa (adaptativa) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.2640 | SUPERA |
| WEGE3 | adapt_03_4_comp_completa (adaptativa) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 1.1493 | abaixo |
| WEGE3 | adapt_03_4_comp_completa (adaptativa) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0964 | SUPERA |

## Conclusão
- A estratégia adaptativa combina componentes por contexto/regime com filtro de não operar.
- Sem estratégia componente com edge individual, a combinação adaptativa também não cria edge reproduzível.
- Nenhuma estratégia adaptativa homologada.
