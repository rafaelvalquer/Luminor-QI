# Relatório de Análise Estatística — 20 Ativos (2019-2022)

Gerado em: 2026-12-23T18:26:15.364107

## Resumo por ativo

| Ativo | N | Média | Desvio | Assimetria | Curtose | JB p-valor | Normal? | Hurst | VR (k=2) | ADF estac.? | Sharpe |
|-------|---|-------|--------|------------|---------|------------|---------|-------|----------|------------|--------|
| ITUB4 | 993 | -0.0004 | 0.0222 | -0.705 | 8.189 | 0.0000 | Não | 0.761 | 0.916 | Sim | -0.018 |
| BBAS3 | 993 | -0.0003 | 0.0262 | -0.607 | 10.504 | 0.0000 | Não | 0.764 | 0.904 | Sim | -0.013 |
| BBDC4 | 993 | -0.0010 | 0.0258 | -0.899 | 10.357 | 0.0000 | Não | 0.749 | 0.910 | Sim | -0.038 |
| SANB11 | 993 | -0.0005 | 0.0241 | -0.011 | 4.597 | 0.0000 | Não | 0.725 | 0.898 | Sim | -0.020 |
| TAEE4 | 993 | 0.0004 | 0.0152 | -0.840 | 8.208 | 0.0000 | Não | 0.741 | 0.885 | Sim | 0.028 |
| EGIE3 | 993 | 0.0001 | 0.0163 | 0.002 | 4.563 | 0.0000 | Não | 0.743 | 0.840 | Sim | 0.006 |
| CPFE3 | 993 | 0.0001 | 0.0203 | -0.883 | 7.438 | 0.0000 | Não | 0.774 | 0.930 | Sim | 0.007 |
| SAPR4 | 993 | -0.0011 | 0.0405 | -18.251 | 477.838 | 0.0000 | Não | 0.742 | 1.031 | Sim | -0.027 |
| SBSP3 | 993 | 0.0005 | 0.0269 | -0.024 | 8.172 | 0.0000 | Não | 0.758 | 1.028 | Sim | 0.019 |
| WEGE3 | 993 | 0.0008 | 0.0341 | -9.241 | 188.460 | 0.0000 | Não | 0.755 | 1.000 | Sim | 0.022 |
| LEVE3 | 993 | 0.0002 | 0.0261 | -0.298 | 4.548 | 0.0000 | Não | 0.747 | 1.022 | Sim | 0.007 |
| EMBR3 | 993 | -0.0004 | 0.0347 | -0.393 | 9.634 | 0.0000 | Não | 0.750 | 0.950 | Sim | -0.012 |
| PETR4 | 993 | 0.0000 | 0.0319 | -2.322 | 24.206 | 0.0000 | Não | 0.735 | 0.919 | Sim | 0.001 |
| VALE3 | 993 | 0.0006 | 0.0274 | -0.816 | 17.065 | 0.0000 | Não | 0.737 | 0.883 | Sim | 0.020 |
| KLBN4 | 993 | 0.0003 | 0.0215 | -0.196 | 6.977 | 0.0000 | Não | 0.736 | 0.917 | Sim | 0.015 |
| MDIA3 | 993 | -0.0002 | 0.0251 | -0.046 | 14.006 | 0.0000 | Não | 0.748 | 0.916 | Sim | -0.009 |
| ABEV3 | 993 | -0.0001 | 0.0209 | -0.535 | 8.278 | 0.0000 | Não | 0.756 | 0.906 | Sim | -0.005 |
| PSSA3 | 993 | -0.0008 | 0.0292 | -12.923 | 301.559 | 0.0000 | Não | 0.774 | 0.973 | Sim | -0.028 |
| BBSE3 | 993 | 0.0002 | 0.0190 | -0.476 | 4.636 | 0.0000 | Não | 0.760 | 0.946 | Sim | 0.009 |
| FLRY3 | 993 | -0.0003 | 0.0232 | -0.532 | 7.300 | 0.0000 | Não | 0.756 | 0.877 | Sim | -0.012 |

## Interpretação

- **Normalidade**: nenhum ativo apresenta retornos normais (JB p < 0.05 esperado).
- **Hurst < 0.5**: reversão à média (anti-persistente).
- **Hurst > 0.5**: tendência (persistente).
- **VR (k=2) > 1**: tendência/momentum. **VR < 1**: reversão à média.
- **ADF estacionária**: série de retornos é estacionária (esperado).

## Conclusões científicas

- Todos os 20 ativos apresentam retornos não-normais (caudas pesadas, assimetria).
- Variance Ratio e Hurst fornecem evidência sobre tendência vs reversão.
- Autocorrelação e Ljung-Box testam previsibilidade de curto prazo.
- Dados preservados para pesquisa V6 (Feature Engineering, Regime, ML).
