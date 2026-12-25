# INDICATOR_AUDIT.md (PTS P1)

## 15 medias movéis auditadas

| Metodo | Status | Observacao |
|--------|--------|------------|
| SMA | OK | Referencia |
| EMA | OK | Referencia |
| WMA | OK | Referencia |
| DEMA | OK | 2*EMA - EMA(EMA) |
| TEMA | OK | 3*EMA - 3*EMA(EMA) + EMA(EMA(EMA)) |
| HMA | CORRIGIDO | WMA_sqrt(n)(2*WMA_n/2 - WMA_n) - fator 2 restaurado |
| RMA | OK | Wilder's (alpha=1/n) |
| ZLEMA | OK | EMA(valor + (valor - valor[lag])) |
| ALMA | OK | Gaussiano ponderado |
| KAMA | CORRIGIDO | Volatilidade com intervalo completo [i-window:i+1] |
| VWMA | OK | Volume-weighted |
| Mediana | OK | Mediana movel da janela |
| Robusta | OK | Alias da mediana (nao e metodo independente) |
| Aparada | OK | Remove trim% de cada extremidade |
| Adaptativa-vol | OK | Alpha ajusta pela relacao vol_curta/vol_longa |

## Correcoes aplicadas

1. **HMA**: omite o fator 2 na formula original. Corrigido: `2*WMA_n/2 - WMA_n`.
2. **KAMA**: volatilidade usava `np.diff(values[i-window+1:i+1])` (intervalo encurtado). Corrigido: `np.diff(values[i-window:i+1])` (intervalo completo).
3. **CDI**: SGS 12 (percentual ao dia) estava sendo tratado como taxa anualizada. Centralizado em `core/macro/cdi.py`.

## Resultado

- 781 testes unitarios passam (4 PostgreSQL offline, esperado).
- Nenhum indicador usa dados futuros (todas janelas olham para o passado).
- Aliases (robusta = mediana) nao contam como metodos independentes.