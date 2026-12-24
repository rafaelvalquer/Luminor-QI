# Campanha QDL-E — Estratégias Híbridas com Teste de Ablação (V6.1)

Gerado em: 2026-12-23T22:45:15.251689
Períodos: 2008-2009, 2020, 2025-2026
Ativos: ITUB4, PETR4, VALE3

## Híbridas testadas

| Híbrida | Tipo | Componentes |
|-------|------|-------------|
| hibrida_01_reversao_adaptativo_intersecao | intersecao (AND) | reversao_robusta, adaptativo |
| hibrida_02_momento_vol_intersecao | intersecao (AND) | momento, vol_dinamica |
| hibrida_03_reversao_equilibrio_uniao | uniao (OR) | reversao_adaptativa, equilibrio |

## Resultado por ativo e híbrida (vs componentes isolados)

| Ativo | Híbrida/Componente | Período | Retorno | Sharpe | Ops | MDD | Buy&Hold | vs B&H |
|-------|--------------------|---------|---------|--------|-----|-----|----------|--------|
| ITUB4 | reversao_robusta (componente) | 2008-2009 | 0.0091 | 0.79 | 12 | 0.0115 | 0.2884 | abaixo |
| ITUB4 | reversao_robusta (componente) | 2020 | -0.0335 | -1.06 | 8 | 0.0471 | -0.1683 | SUPERA |
| ITUB4 | reversao_robusta (componente) | 2025-2026 | -0.0250 | -0.69 | 36 | 0.0473 | 0.2813 | abaixo |
| ITUB4 | adaptativo_nao_operar (componente) | 2008-2009 | -0.0057 | -0.45 | 6 | 0.0160 | 0.2884 | abaixo |
| ITUB4 | adaptativo_nao_operar (componente) | 2020 | 0.0202 | 0.73 | 18 | 0.0208 | -0.1683 | SUPERA |
| ITUB4 | adaptativo_nao_operar (componente) | 2025-2026 | 0.0013 | 0.04 | 30 | 0.0179 | 0.2813 | abaixo |
| ITUB4 | momento_ajustado_risco (componente) | 2008-2009 | -0.0115 | -0.62 | 12 | 0.0248 | 0.2884 | abaixo |
| ITUB4 | momento_ajustado_risco (componente) | 2020 | -0.0014 | -0.08 | 28 | 0.0391 | -0.1683 | SUPERA |
| ITUB4 | momento_ajustado_risco (componente) | 2025-2026 | -0.0308 | -0.64 | 38 | 0.0366 | 0.2813 | abaixo |
| ITUB4 | volatilidade_dinamica (componente) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2884 | abaixo |
| ITUB4 | volatilidade_dinamica (componente) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1683 | SUPERA |
| ITUB4 | volatilidade_dinamica (componente) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2813 | abaixo |
| ITUB4 | reversao_adaptativa (componente) | 2008-2009 | 0.0044 | 0.99 | 6 | 0.0037 | 0.2884 | abaixo |
| ITUB4 | reversao_adaptativa (componente) | 2020 | -0.0513 | -1.84 | 12 | 0.0534 | -0.1683 | SUPERA |
| ITUB4 | reversao_adaptativa (componente) | 2025-2026 | 0.0024 | 0.09 | 18 | 0.0127 | 0.2813 | abaixo |
| ITUB4 | equilibrio_dinamico (componente) | 2008-2009 | 0.0081 | 1.17 | 4 | 0.0049 | 0.2884 | abaixo |
| ITUB4 | equilibrio_dinamico (componente) | 2020 | -0.0397 | -1.15 | 34 | 0.0540 | -0.1683 | SUPERA |
| ITUB4 | equilibrio_dinamico (componente) | 2025-2026 | -0.0141 | -0.37 | 50 | 0.0330 | 0.2813 | abaixo |
| ITUB4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2008-2009 | 0.0075 | 0.58 | 4 | 0.0129 | 0.2884 | abaixo |
| ITUB4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1683 | SUPERA |
| ITUB4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2025-2026 | -0.0055 | -0.09 | 8 | 0.0452 | 0.2813 | abaixo |
| ITUB4 | hibrida_02_momento_vol_intersecao (híbrida) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2884 | abaixo |
| ITUB4 | hibrida_02_momento_vol_intersecao (híbrida) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1683 | SUPERA |
| ITUB4 | hibrida_02_momento_vol_intersecao (híbrida) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.2813 | abaixo |
| ITUB4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2008-2009 | 0.0074 | 1.08 | 6 | 0.0049 | 0.2884 | abaixo |
| ITUB4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2020 | -0.0489 | -1.39 | 48 | 0.0630 | -0.1683 | SUPERA |
| ITUB4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2025-2026 | -0.0258 | -0.75 | 68 | 0.0432 | 0.2813 | abaixo |
| PETR4 | reversao_robusta (componente) | 2008-2009 | -0.0421 | -0.76 | 36 | 0.0593 | -0.5783 | SUPERA |
| PETR4 | reversao_robusta (componente) | 2020 | -0.0502 | -1.40 | 16 | 0.0585 | -0.0769 | SUPERA |
| PETR4 | reversao_robusta (componente) | 2025-2026 | -0.0413 | -1.05 | 24 | 0.0487 | 0.1305 | abaixo |
| PETR4 | adaptativo_nao_operar (componente) | 2008-2009 | -0.0577 | -0.67 | 22 | 0.0754 | -0.5783 | SUPERA |
| PETR4 | adaptativo_nao_operar (componente) | 2020 | 0.0389 | 1.62 | 10 | 0.0096 | -0.0769 | SUPERA |
| PETR4 | adaptativo_nao_operar (componente) | 2025-2026 | 0.0233 | 0.46 | 24 | 0.0453 | 0.1305 | abaixo |
| PETR4 | momento_ajustado_risco (componente) | 2008-2009 | -0.0780 | -0.86 | 48 | 0.1075 | -0.5783 | SUPERA |
| PETR4 | momento_ajustado_risco (componente) | 2020 | 0.0196 | 0.63 | 26 | 0.0321 | -0.0769 | SUPERA |
| PETR4 | momento_ajustado_risco (componente) | 2025-2026 | 0.0000 | 0.01 | 30 | 0.0400 | 0.1305 | abaixo |
| PETR4 | volatilidade_dinamica (componente) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.5783 | SUPERA |
| PETR4 | volatilidade_dinamica (componente) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0769 | SUPERA |
| PETR4 | volatilidade_dinamica (componente) | 2025-2026 | -0.0006 | -0.27 | 2 | 0.0015 | 0.1305 | abaixo |
| PETR4 | reversao_adaptativa (componente) | 2008-2009 | -0.0070 | -0.18 | 18 | 0.0167 | -0.5783 | SUPERA |
| PETR4 | reversao_adaptativa (componente) | 2020 | -0.0048 | -0.23 | 8 | 0.0138 | -0.0769 | SUPERA |
| PETR4 | reversao_adaptativa (componente) | 2025-2026 | -0.0274 | -1.22 | 6 | 0.0364 | 0.1305 | abaixo |
| PETR4 | equilibrio_dinamico (componente) | 2008-2009 | -0.0497 | -0.64 | 52 | 0.0838 | -0.5783 | SUPERA |
| PETR4 | equilibrio_dinamico (componente) | 2020 | -0.0181 | -0.39 | 26 | 0.0595 | -0.0769 | SUPERA |
| PETR4 | equilibrio_dinamico (componente) | 2025-2026 | -0.0553 | -1.60 | 46 | 0.0602 | 0.1305 | abaixo |
| PETR4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2008-2009 | -0.0091 | -0.15 | 8 | 0.0412 | -0.5783 | SUPERA |
| PETR4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2020 | 0.0025 | 1.18 | 2 | 0.0007 | -0.0769 | SUPERA |
| PETR4 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2025-2026 | 0.0243 | 0.40 | 4 | 0.0543 | 0.1305 | abaixo |
| PETR4 | hibrida_02_momento_vol_intersecao (híbrida) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.5783 | SUPERA |
| PETR4 | hibrida_02_momento_vol_intersecao (híbrida) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | -0.0769 | SUPERA |
| PETR4 | hibrida_02_momento_vol_intersecao (híbrida) | 2025-2026 | 0.0000 | 0.00 | 0 | 0.0000 | 0.1305 | abaixo |
| PETR4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2008-2009 | -0.0591 | -0.76 | 68 | 0.0874 | -0.5783 | SUPERA |
| PETR4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2020 | -0.0151 | -0.28 | 44 | 0.0679 | -0.0769 | SUPERA |
| PETR4 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2025-2026 | -0.0587 | -1.72 | 48 | 0.0636 | 0.1305 | abaixo |
| VALE3 | reversao_robusta (componente) | 2008-2009 | 0.0631 | 0.99 | 36 | 0.0249 | -0.1451 | SUPERA |
| VALE3 | reversao_robusta (componente) | 2020 | 0.0101 | 0.31 | 14 | 0.0298 | 0.6096 | abaixo |
| VALE3 | reversao_robusta (componente) | 2025-2026 | -0.0341 | -0.90 | 34 | 0.0519 | 0.0276 | abaixo |
| VALE3 | adaptativo_nao_operar (componente) | 2008-2009 | 0.0056 | 0.11 | 28 | 0.0344 | -0.1451 | SUPERA |
| VALE3 | adaptativo_nao_operar (componente) | 2020 | 0.0129 | 0.50 | 18 | 0.0283 | 0.6096 | abaixo |
| VALE3 | adaptativo_nao_operar (componente) | 2025-2026 | -0.0499 | -1.30 | 36 | 0.0547 | 0.0276 | abaixo |
| VALE3 | momento_ajustado_risco (componente) | 2008-2009 | -0.0305 | -0.41 | 40 | 0.0718 | -0.1451 | SUPERA |
| VALE3 | momento_ajustado_risco (componente) | 2020 | 0.0509 | 1.71 | 22 | 0.0178 | 0.6096 | abaixo |
| VALE3 | momento_ajustado_risco (componente) | 2025-2026 | -0.0023 | -0.04 | 28 | 0.0441 | 0.0276 | abaixo |
| VALE3 | volatilidade_dinamica (componente) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1451 | SUPERA |
| VALE3 | volatilidade_dinamica (componente) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 0.6096 | abaixo |
| VALE3 | volatilidade_dinamica (componente) | 2025-2026 | 0.0048 | 0.80 | 8 | 0.0014 | 0.0276 | abaixo |
| VALE3 | reversao_adaptativa (componente) | 2008-2009 | -0.0204 | -0.25 | 14 | 0.0837 | -0.1451 | SUPERA |
| VALE3 | reversao_adaptativa (componente) | 2020 | 0.0184 | 0.61 | 16 | 0.0265 | 0.6096 | abaixo |
| VALE3 | reversao_adaptativa (componente) | 2025-2026 | 0.0050 | 0.58 | 18 | 0.0044 | 0.0276 | abaixo |
| VALE3 | equilibrio_dinamico (componente) | 2008-2009 | -0.0348 | -0.40 | 66 | 0.0837 | -0.1451 | SUPERA |
| VALE3 | equilibrio_dinamico (componente) | 2020 | -0.0168 | -0.43 | 26 | 0.0345 | 0.6096 | abaixo |
| VALE3 | equilibrio_dinamico (componente) | 2025-2026 | -0.0304 | -0.77 | 54 | 0.0415 | 0.0276 | abaixo |
| VALE3 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2008-2009 | 0.0059 | 0.22 | 4 | 0.0149 | -0.1451 | SUPERA |
| VALE3 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2020 | 0.0543 | 1.89 | 6 | 0.0220 | 0.6096 | abaixo |
| VALE3 | hibrida_01_reversao_adaptativo_intersecao (híbrida) | 2025-2026 | -0.0005 | -0.00 | 10 | 0.0396 | 0.0276 | abaixo |
| VALE3 | hibrida_02_momento_vol_intersecao (híbrida) | 2008-2009 | 0.0000 | 0.00 | 0 | 0.0000 | -0.1451 | SUPERA |
| VALE3 | hibrida_02_momento_vol_intersecao (híbrida) | 2020 | 0.0000 | 0.00 | 0 | 0.0000 | 0.6096 | abaixo |
| VALE3 | hibrida_02_momento_vol_intersecao (híbrida) | 2025-2026 | -0.0050 | -0.05 | 2 | 0.0586 | 0.0276 | abaixo |
| VALE3 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2008-2009 | -0.0367 | -0.42 | 80 | 0.0891 | -0.1451 | SUPERA |
| VALE3 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2020 | -0.0090 | -0.20 | 40 | 0.0281 | 0.6096 | abaixo |
| VALE3 | hibrida_03_reversao_equilibrio_uniao (híbrida) | 2025-2026 | -0.0392 | -1.02 | 68 | 0.0489 | 0.0276 | abaixo |

## Conclusão do teste de ablação
- Cada híbrida foi comparada contra seus componentes isolados.
- Se a híbrida não supera consistentemente os componentes, a combinação não adiciona valor.
- Nenhuma estratégia híbrida homologada (sem edge fora da amostra).
