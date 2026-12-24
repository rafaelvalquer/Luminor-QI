# STRATEGY_RESULTS.md — Luminor QI V6.2 (ETAPA 9)

> Resultados por estratégia/experimento. Dados completos em
> `reports/research/v62/qdl_v62/qdl_v62_resultados.csv` e `.json`.
> Este resumo é derivado; a fonte primária é o CSV/JSON.

## 1. Por que não há HOMOLOGADAS

Critérios exigidos (item 19): retorno líquido > 0; expectativa matemática > 0;
amostra suficiente; robustez temporal; controle de risco; custos realistas;
evidência estatística; estabilidade de parâmetros; comparação válida com
benchmarks. Nenhuma estratégia atinge todos, com consistência em ≥2 períodos
e sobrevivência a custos elevados.

## 2. Resumo por estratégia (QDL-V6.2, 10 ativos × 3 períodos = 27 execuções/cada)

| Estratégia | Exec. | Média retorno | Períodos + | Classificação consolidada |
|-----------|-------|---------------|-----------|---------------------------|
| v6_exp_01_reversao_robusta | 27 | −0,0162 | 5 | DESCARTADA |
| v6_exp_02_momentum_risco | 27 | −0,0164 | 8 | DESCARTADA |
| v6_exp_03_reversao_adaptativa | 27 | −0,0111 | 8 | DESCARTADA |
| v6_exp_04_equilibrio_dinamico | 27 | −0,0281 | 2 | DESCARTADA |
| v6_exp_05_processo_estocastico | 27 | +0,0034 | 9 | EXPLORATÓRIA |
| v6_exp_06_probabilidade_condicional | 27 | −0,0495 | 2 | DESCARTADA |
| v6_exp_07_pares_estatisticos | 27 | 0 (sem métrica) | 0 | INCONCLUSIVA (requer par) |
| v6_exp_08_forca_relativa_setorial | 27 | 0 (sem métrica) | 0 | INCONCLUSIVA (requer setor) |
| v6_exp_09_volatilidade_dinamica | 27 | −0,0020 | 1 | DESCARTADA |
| v6_exp_10_regimes_mercado | 27 | −0,1252 | 0 | DESCARTADA |
| v6_exp_11_regressao_probabilistica | 27 | 0 (sem métrica) | 0 | DESCARTADA |
| v6_exp_13_expressao_simbolica | 27 | −0,0433 | 2 | DESCARTADA |
| v6_exp_14_hibrido_kalman_reversao | 27 | −0,0281 | 2 | DESCARTADA |
| v6_exp_14_hibrido_garch_momentum | 27 | −0,0043 | 14 | DESCARTADA |
| v6_exp_15_adaptativo_nao_operar | 27 | −0,0025 | 11 | DESCARTADA |
| H-26-volume-real | 27 | −0,0016 | 12 | DESCARTADA |

(Mediana/média sobre execuções; "períodos +" = execuções com retorno > 0.)

## 3. Comparação com B&H (exemplos, ajustado)

- PETR4 2010–2026: B&H ≈ +9,66% (ajustado=bruto, sem splits no período).
- WEGE3 2010–2026: B&H ajustado ≈ +925% vs bruto ≈ +156% (splits 2015/2021).
- Estratégias raramente superam B&H em ativos de tendência; quando não superam,
  classificadas DESCARTADA ("não supera B&H").

## 4. Exposição e turnover (comparabilidade)

- B&H: exposição média ≈ 1,0; turnover ≈ 2 (compra+liq).
- Estratégias com fator 0,1 e sinais esparsos: exposição < 1 e turnover
  variável; retorno ajustado à exposição reportado com ressalva.
- Estratégias SEM OPERAÇÕES (55 execuções): não têm Sharpe/neutro; sem trades.

## 5. Custos elevados (sobrevivência)

Execuções com corretagem 0,5%/slippage 0,5%: as poucas positivas em base
geralmente ficam ≤ 0 ou EXPLORATÓRIA; nenhuma PROMISSORA. Ver coluna
`custos_caro_retorno` no CSV.

## 6. Arquivos

- `qdl_v62_resultados.csv` (uma linha por execução, com B&H, custos caro,
  exposição, turnover, classificação, motivo, motor/commit).
- `qdl_v62_resultados.json` (registros + resumo).
- `qdl_v62_relatorio.md` (resumo/ contagens).
