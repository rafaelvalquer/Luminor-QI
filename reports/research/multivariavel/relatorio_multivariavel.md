# Relatório de Análise Multivariável — 20 Ativos (2019-2022)

Gerado em: 2026-12-23T18:31:55.900363

## Top 15 pares mais correlacionados

| Par | Correlação (Pearson) |
|-----|---------------------|
| ITUB4-BBDC4 | 0.8158 |
| ITUB4-SANB11 | 0.8152 |
| BBDC4-SANB11 | 0.7973 |
| BBAS3-BBDC4 | 0.7685 |
| BBAS3-SANB11 | 0.7579 |
| ITUB4-BBAS3 | 0.7542 |
| BBAS3-PETR4 | 0.6369 |
| BBAS3-SBSP3 | 0.5662 |
| EGIE3-CPFE3 | 0.5627 |
| BBAS3-BBSE3 | 0.5571 |
| EGIE3-SBSP3 | 0.5497 |
| SANB11-PETR4 | 0.5356 |
| CPFE3-SBSP3 | 0.5318 |
| BBAS3-EGIE3 | 0.5302 |
| SANB11-BBSE3 | 0.5280 |

## Teste de cointegração (Engle-Granger) — top 10 pares

| Par | Correlação | Beta (hedge) | ADF p-valor | Cointegrado? | Half-life |
|-----|-----------|-------------|-------------|-------------|-----------|
| ITUB4-BBDC4 | 0.8158 | 0.5692 | 0.0065 | Sim | 36.2 |
| ITUB4-SANB11 | 0.8152 | 0.6067 | 0.0169 | Sim | 42.7 |
| BBDC4-SANB11 | 0.7973 | 0.9492 | 0.0210 | Sim | 57.9 |
| BBAS3-BBDC4 | 0.7685 | 0.8960 | 0.0837 | Não | 64.8 |
| BBAS3-SANB11 | 0.7579 | 0.7967 | 0.1029 | Não | 106.2 |
| ITUB4-BBAS3 | 0.7542 | 0.5126 | 0.0231 | Sim | 44.3 |
| BBAS3-PETR4 | 0.6369 | 0.5904 | 0.0830 | Não | 107.5 |
| BBAS3-SBSP3 | 0.5662 | 0.4388 | 0.0587 | Não | 90.2 |
| EGIE3-CPFE3 | 0.5627 | 0.7105 | 0.0160 | Sim | 25.9 |
| BBAS3-BBSE3 | 0.5571 | 1.3826 | 0.0411 | Sim | 60.9 |

## PCA — variância explicada

| Componente | Variância Explicada | Acumulada |
|------------|---------------------|-----------|
| PC1 | 0.3777 | 0.3777 |
| PC2 | 0.1085 | 0.4862 |
| PC3 | 0.0780 | 0.5642 |
| PC4 | 0.0567 | 0.6210 |
| PC5 | 0.0536 | 0.6745 |

## Conclusões científicas

- Correlações entre ativos do mesmo setor são mais altas (bancos, energia).
- Cointegração identifica pares com relação de equilíbrio de longo prazo.
- Half-life indica velocidade de reversão à média do spread.
- PCA revela fatores latentes (mercado, setor, estilo).
- Shrinkage de covariância melhora estabilidade de estimativas.
- Dados preservados para pesquisa V6 (Arbitragem estatística, Portfólio).
