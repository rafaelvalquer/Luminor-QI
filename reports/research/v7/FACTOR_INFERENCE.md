# V7 — Inferência formal de fatores e interações/ablação

Gerado em: 2026-12-24T12:38:44.570705

## Ranking por fator (média sobre horizontes)

| Fator | Origem | configs | IC médio (média) | t mín | Classificação (consolidada) |
|-------|--------|---------|------------------|-------|---------------------------|
| preco:momentum_126 | preco | 3 | +0.0280 | 2.14 | EXPLORATÓRIA |
| preco:interacao_low_vol_20_x_vol_60 | preco_interacao | 3 | +0.0233 | 1.39 | PROMISSORA |
| macro_selic_nivel | macro_temporal | 1 | +0.0090 | 0.40 | EXPLORATÓRIA |
| macro_cdi_nivel | macro_temporal | 1 | +0.0090 | 0.40 | EXPLORATÓRIA |
| preco:momentum_20 | preco | 3 | +0.0004 | -2.89 | EXPLORATÓRIA |
| preco:interacao_macro_selic_x_momentum_20 | preco_interacao | 3 | +0.0004 | -2.89 | EXPLORATÓRIA |
| preco:interacao_momentum_20_x_low_vol_20 | preco_interacao | 3 | +0.0003 | -1.59 | EXPLORATÓRIA |
| preco:low_vol_20 | preco | 3 | -0.0198 | -7.82 | DESCARTADA |
| preco:vol_60 | preco | 3 | -0.0236 | -6.84 | DESCARTADA |
| preco:interacao_momentum_126_x_low_vol_60 | preco_interacao | 3 | -0.0289 | -7.98 | DESCARTADA |

## Registros por fator/horizontes (Holm)

| Fator | H | T | IC médio | ICIR | t | p | p Holm | Classificação |
|-------|---|---|---|---|---|---|--------|---------------|
| preco:momentum_20 | 5 | 2946 | -0.0146 | -0.05 | -2.89 | 0.00388 | 0.062 | DESCARTADA |
| preco:momentum_20 | 20 | 2931 | +0.0037 | +0.01 | +0.74 | 0.461 | 1 | EXPLORATÓRIA |
| preco:momentum_20 | 60 | 2891 | +0.0121 | +0.04 | +2.40 | 0.0164 | 0.213 | EXPLORATÓRIA |
| preco:momentum_126 | 5 | 2840 | +0.0115 | +0.04 | +2.14 | 0.0323 | 0.355 | EXPLORATÓRIA |
| preco:momentum_126 | 20 | 2825 | +0.0314 | +0.11 | +5.95 | 2.74e-09 | 5.76e-08 | EXPLORATÓRIA |
| preco:momentum_126 | 60 | 2785 | +0.0410 | +0.14 | +7.44 | 9.86e-14 | 2.37e-12 | EXPLORATÓRIA |
| preco:low_vol_20 | 5 | 2946 | -0.0026 | -0.01 | -0.52 | 0.606 | 1 | DESCARTADA |
| preco:low_vol_20 | 20 | 2931 | -0.0159 | -0.06 | -3.10 | 0.00192 | 0.0326 | DESCARTADA |
| preco:low_vol_20 | 60 | 2891 | -0.0409 | -0.15 | -7.82 | 5.31e-15 | 1.33e-13 | DESCARTADA |
| preco:vol_60 | 5 | 2906 | -0.0069 | -0.02 | -1.32 | 0.186 | 1 | DESCARTADA |
| preco:vol_60 | 20 | 2891 | -0.0268 | -0.10 | -5.11 | 3.19e-07 | 6.06e-06 | DESCARTADA |
| preco:vol_60 | 60 | 2851 | -0.0370 | -0.13 | -6.84 | 7.92e-12 | 1.74e-10 | DESCARTADA |
| preco:interacao_momentum_20_x_low_vol_20 | 5 | 2946 | +0.0131 | +0.05 | +2.53 | 0.0113 | 0.158 | EXPLORATÓRIA |
| preco:interacao_momentum_126_x_low_vol_60 | 5 | 2840 | -0.0108 | -0.04 | -1.98 | 0.0475 | 0.475 | DESCARTADA |
| preco:interacao_low_vol_20_x_vol_60 | 5 | 2906 | +0.0072 | +0.03 | +1.39 | 0.164 | 1 | EXPLORATÓRIA |
| preco:interacao_macro_selic_x_momentum_20 | 5 | 2946 | -0.0146 | -0.05 | -2.89 | 0.00388 | 0.062 | DESCARTADA |
| preco:interacao_momentum_20_x_low_vol_20 | 20 | 2931 | -0.0039 | -0.01 | -0.74 | 0.456 | 1 | DESCARTADA |
| preco:interacao_momentum_126_x_low_vol_60 | 20 | 2825 | -0.0318 | -0.11 | -5.94 | 2.91e-09 | 5.82e-08 | DESCARTADA |
| preco:interacao_low_vol_20_x_vol_60 | 20 | 2891 | +0.0245 | +0.09 | +4.59 | 4.37e-06 | 7.87e-05 | PROMISSORA |
| preco:interacao_macro_selic_x_momentum_20 | 20 | 2931 | +0.0037 | +0.01 | +0.74 | 0.461 | 1 | EXPLORATÓRIA |
| preco:interacao_momentum_20_x_low_vol_20 | 60 | 2891 | -0.0082 | -0.03 | -1.59 | 0.111 | 1 | DESCARTADA |
| preco:interacao_momentum_126_x_low_vol_60 | 60 | 2785 | -0.0442 | -0.15 | -7.98 | 1.41e-15 | 3.67e-14 | DESCARTADA |
| preco:interacao_low_vol_20_x_vol_60 | 60 | 2851 | +0.0383 | +0.13 | +7.03 | 2.07e-12 | 4.75e-11 | PROMISSORA |
| preco:interacao_macro_selic_x_momentum_20 | 60 | 2891 | +0.0121 | +0.04 | +2.40 | 0.0164 | 0.213 | EXPLORATÓRIA |
| macro_selic_nivel | 20 | 1986 | +0.0090 | +nan | +0.40 | 0.689 | 1 | EXPLORATÓRIA |
| macro_cdi_nivel | 20 | 1986 | +0.0090 | +nan | +0.40 | 0.689 | 1 | EXPLORATÓRIA |

## Fundamentais

- PENDENTE_BLOQUEIO: CVM 404/não confirmado; sem dados reais. Motor implementado.
- CAMP-A e fundamentais: pendentes (coleta CVM legítima).

## Notas

- IC por data (transversal) com n>=10 ativos; t = mean/(mdev/sqrt(T));
Holm-Bonferroni sobre todos os testes; PROMISSORA exige IC>0, sig. p/0,05
após Holm e frac_positiva>=0,5. Interações/ablação incluidas.
- Macro: IC temporal (série) com t aproximado; SGS sem vintages.
- Sem homologações.
