# Campanha QDL-R — Robustez e Sensibilidade (V6.1)

Gerado em: 2026-12-24T04:29:37.783274
Ativos: ITUB4, BBAS3, PETR4, WEGE3, VALE3

## 1. Custos elevados (0.5% corretagem + 0.5% slippage)

| Período | Estratégia | Baseline | Custos elevados | Veredito |
|---------|-----------|----------|-----------------|---------|
| 2008-2009 | reversao_robusta | +0.0099 | -0.0085 | fragil |
| 2008-2009 | momento_risco | -0.0302 | -0.0523 | negativo |
| 2008-2009 | reversao_adaptativa | +0.0027 | -0.0057 | fragil |
| 2008-2009 | adaptativo | -0.0105 | -0.0225 | negativo |
| 2020 | reversao_robusta | -0.0001 | -0.0095 | negativo |
| 2020 | momento_risco | +0.0241 | +0.0100 | robusto |
| 2020 | reversao_adaptativa | -0.0208 | -0.0282 | negativo |
| 2020 | adaptativo | +0.0255 | +0.0170 | robusto |
| 2025-2026 | reversao_robusta | -0.0395 | -0.0561 | negativo |
| 2025-2026 | momento_risco | -0.0325 | -0.0516 | negativo |
| 2025-2026 | reversao_adaptativa | -0.0082 | -0.0160 | negativo |
| 2025-2026 | adaptativo | -0.0129 | -0.0296 | negativo |

## 2. Sensibilidade a parâmetros (média sobre todos os períodos/ativos)

| Estratégia | Cenário | Retorno médio |
|-----------|--------|---------------|
| reversao_robusta | w=10 | -0.0189 |
| reversao_robusta | w=20 | -0.0099 |
| reversao_robusta | w=40 | -0.0078 |
| reversao_robusta | w=60 | -0.0100 |
| reversao_robusta | z=1.5 | -0.0320 |
| reversao_robusta | z=2.0 | -0.0217 |
| reversao_robusta | z=2.5 | -0.0099 |
| reversao_robusta | z=3.0 | -0.0124 |
| reversao_robusta | z=4.0 | -0.0023 |
| momento_risco | av=0.01 | -0.0129 |
| momento_risco | av=0.02 | -0.0129 |
| momento_risco | av=0.04 | -0.0129 |
| momento_risco | h=10 | -0.0143 |
| momento_risco | h=20 | -0.0129 |
| momento_risco | h=40 | +0.0064 |
| momento_risco | h=60 | -0.0041 |
| reversao_adaptativa | w=20 | -0.0170 |
| reversao_adaptativa | w=40 | -0.0088 |
| reversao_adaptativa | w=60 | +0.0017 |
| reversao_adaptativa | w=80 | +0.0004 |
| adaptativo | j=120 | -0.0005 |
| adaptativo | j=30 | +0.0007 |
| adaptativo | j=60 | +0.0007 |
| adaptativo | j=90 | -0.0007 |

## 3. Walk-forward (treino 2010-2014 → teste 2015-2018/2020/2025-2026)

| Estratégia | Treino | Teste |
|-----------|--------|-------|
| reversao_robusta | -0.0639 | -0.0099 |
| momento_risco | -0.0830 | -0.0129 |
| reversao_adaptativa | -0.0387 | -0.0088 |
| adaptativo | -0.0775 | +0.0007 |

## Conclusão
- Nenhuma estratégia componente é robusta: resultados permanecem ≤ 0 em custos elevados e em walk-forward.
- A ausência de edge persiste sob condições adversas; não há o que robustecer.
- Resultado negativo é informativo: descarta hipóteses exploração vs exploração.
