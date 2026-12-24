# FACTOR_WALKFORWARD.md — Validação out-of-sample (embargo)

IC transversal calculado **apenas no ano de teste**, com treino até o
ano anterior (embargo de 1 ano: dados do ano de teste e do ano imediatamente
anterior não usados no treino).

| fator | H | n anos | IC médio OOS | frac anos IC>0 |
|---|---|---|---|---|
| inter_lowvol20_x_vol60 | 5 | 11 | +0.0116 | 0.64 |
| inter_lowvol20_x_vol60 | 20 | 11 | +0.0364 | 0.64 |
| inter_lowvol20_x_vol60 | 60 | 11 | +0.0519 | 0.64 |
| mom126 | 5 | 11 | +0.0095 | 0.55 |
| mom126 | 20 | 11 | +0.0240 | 0.45 |
| mom126 | 60 | 11 | +0.0337 | 0.36 |

## IC por ano

| fator | H | ano | IC |
|---|---|---|---|
| inter_lowvol20_x_vol60 | 5 | 2016 | +0.0225 |
| inter_lowvol20_x_vol60 | 5 | 2017 | +0.0210 |
| inter_lowvol20_x_vol60 | 5 | 2018 | +0.0207 |
| inter_lowvol20_x_vol60 | 5 | 2019 | -0.0298 |
| inter_lowvol20_x_vol60 | 5 | 2020 | +0.0252 |
| inter_lowvol20_x_vol60 | 5 | 2021 | +0.0672 |
| inter_lowvol20_x_vol60 | 5 | 2022 | -0.0404 |
| inter_lowvol20_x_vol60 | 5 | 2023 | +0.0537 |
| inter_lowvol20_x_vol60 | 5 | 2024 | +0.0158 |
| inter_lowvol20_x_vol60 | 5 | 2025 | -0.0112 |
| inter_lowvol20_x_vol60 | 5 | 2026 | -0.0174 |
| inter_lowvol20_x_vol60 | 20 | 2016 | +0.1478 |
| inter_lowvol20_x_vol60 | 20 | 2017 | -0.0064 |
| inter_lowvol20_x_vol60 | 20 | 2018 | +0.0661 |
| inter_lowvol20_x_vol60 | 20 | 2019 | -0.0255 |
| inter_lowvol20_x_vol60 | 20 | 2020 | +0.0539 |
| inter_lowvol20_x_vol60 | 20 | 2021 | +0.1367 |
| inter_lowvol20_x_vol60 | 20 | 2022 | -0.0377 |
| inter_lowvol20_x_vol60 | 20 | 2023 | +0.0994 |
| inter_lowvol20_x_vol60 | 20 | 2024 | +0.0294 |
| inter_lowvol20_x_vol60 | 20 | 2025 | +0.0181 |
| inter_lowvol20_x_vol60 | 20 | 2026 | -0.0815 |
| inter_lowvol20_x_vol60 | 60 | 2016 | +0.2327 |
| inter_lowvol20_x_vol60 | 60 | 2017 | -0.0288 |
| inter_lowvol20_x_vol60 | 60 | 2018 | +0.1404 |
| inter_lowvol20_x_vol60 | 60 | 2019 | -0.0096 |
| inter_lowvol20_x_vol60 | 60 | 2020 | +0.1000 |
| inter_lowvol20_x_vol60 | 60 | 2021 | +0.1858 |
| inter_lowvol20_x_vol60 | 60 | 2022 | -0.0323 |
| inter_lowvol20_x_vol60 | 60 | 2023 | +0.1736 |
| inter_lowvol20_x_vol60 | 60 | 2024 | +0.0034 |
| inter_lowvol20_x_vol60 | 60 | 2025 | +0.0351 |
| inter_lowvol20_x_vol60 | 60 | 2026 | -0.2290 |
| mom126 | 5 | 2016 | +0.0632 |
| mom126 | 5 | 2017 | -0.0459 |
| mom126 | 5 | 2018 | +0.0060 |
| mom126 | 5 | 2019 | +0.0289 |
| mom126 | 5 | 2020 | +0.0787 |
| mom126 | 5 | 2021 | +0.0105 |
| mom126 | 5 | 2022 | -0.0067 |
| mom126 | 5 | 2023 | -0.0299 |
| mom126 | 5 | 2024 | +0.0474 |
| mom126 | 5 | 2025 | -0.0215 |
| mom126 | 5 | 2026 | -0.0269 |
| mom126 | 20 | 2016 | +0.1361 |
| mom126 | 20 | 2017 | -0.0284 |
| mom126 | 20 | 2018 | -0.0251 |
| mom126 | 20 | 2019 | +0.1336 |
| mom126 | 20 | 2020 | +0.1315 |
| mom126 | 20 | 2021 | +0.0270 |
| mom126 | 20 | 2022 | -0.0117 |
| mom126 | 20 | 2023 | -0.0776 |
| mom126 | 20 | 2024 | +0.1233 |
| mom126 | 20 | 2025 | -0.0669 |
| mom126 | 20 | 2026 | -0.0776 |
| mom126 | 60 | 2016 | +0.2110 |
| mom126 | 60 | 2017 | -0.0878 |
| mom126 | 60 | 2018 | -0.0216 |
| mom126 | 60 | 2019 | +0.2494 |
| mom126 | 60 | 2020 | +0.1694 |
| mom126 | 60 | 2021 | -0.0182 |
| mom126 | 60 | 2022 | -0.0329 |
| mom126 | 60 | 2023 | -0.1241 |
| mom126 | 60 | 2024 | +0.1743 |
| mom126 | 60 | 2025 | -0.1108 |
| mom126 | 60 | 2026 | -0.0382 |
