# V7 — Inferência formal de fatores e interações/ablação

Gerado em: 2026-12-24T12:19:42.454451

## Ranking por fator (média sobre horizontes)

| Fator | Origem | configs | IC médio (média) | t mín | Classificação (consolidada) |
|-------|--------|---------|------------------|-------|---------------------------|
| preco:momentum_126 | preco | 3 | +0.0280 | 2.14 | EXPLORATÓRIA |
| macro_selic_nivel | macro_temporal | 1 | +0.0090 | 0.40 | EXPLORATÓRIA |
| macro_cdi_nivel | macro_temporal | 1 | +0.0090 | 0.40 | EXPLORATÓRIA |
| preco:momentum_20 | preco | 3 | +0.0004 | -2.89 | EXPLORATÓRIA |
| preco:interacao_momentum_x_lowvol | preco_interacao | 1 | -0.0039 | -0.74 | DESCARTADA |
| preco:low_vol_20 | preco | 3 | -0.0198 | -7.82 | DESCARTADA |
| preco:vol_60 | preco | 3 | -0.0236 | -6.84 | DESCARTADA |

## Registros por fator/horizontes (Holm)

| Fator | H | T | IC médio | ICIR | t | p | p Holm | Classificação |
|-------|---|---|---|---|---|---|--------|---------------|
| preco:momentum_20 | 5 | 2946 | -0.0146 | -0.05 | -2.89 | 0.00388 | 0.0349 | DESCARTADA |
| preco:momentum_20 | 20 | 2931 | +0.0037 | +0.01 | +0.74 | 0.461 | 1 | EXPLORATÓRIA |
| preco:momentum_20 | 60 | 2891 | +0.0121 | +0.04 | +2.40 | 0.0164 | 0.131 | EXPLORATÓRIA |
| preco:momentum_126 | 5 | 2840 | +0.0115 | +0.04 | +2.14 | 0.0323 | 0.226 | EXPLORATÓRIA |
| preco:momentum_126 | 20 | 2825 | +0.0314 | +0.11 | +5.95 | 2.74e-09 | 3.29e-08 | EXPLORATÓRIA |
| preco:momentum_126 | 60 | 2785 | +0.0410 | +0.14 | +7.44 | 9.86e-14 | 1.38e-12 | EXPLORATÓRIA |
| preco:low_vol_20 | 5 | 2946 | -0.0026 | -0.01 | -0.52 | 0.606 | 1 | DESCARTADA |
| preco:low_vol_20 | 20 | 2931 | -0.0159 | -0.06 | -3.10 | 0.00192 | 0.0192 | DESCARTADA |
| preco:low_vol_20 | 60 | 2891 | -0.0409 | -0.15 | -7.82 | 5.31e-15 | 7.96e-14 | DESCARTADA |
| preco:vol_60 | 5 | 2906 | -0.0069 | -0.02 | -1.32 | 0.186 | 1 | DESCARTADA |
| preco:vol_60 | 20 | 2891 | -0.0268 | -0.10 | -5.11 | 3.19e-07 | 3.51e-06 | DESCARTADA |
| preco:vol_60 | 60 | 2851 | -0.0370 | -0.13 | -6.84 | 7.92e-12 | 1.03e-10 | DESCARTADA |
| preco:interacao_momentum_x_lowvol | 20 | 2931 | -0.0039 | -0.01 | -0.74 | 0.456 | 1 | DESCARTADA |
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
