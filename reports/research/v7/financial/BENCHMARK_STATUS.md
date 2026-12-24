# BENCHMARK_STATUS.md — Motor de Benchmarks Financeiros (ETAPA 2 / P2)

Status: **módulo implementado e testado**; dados de referência parcialmente
bloqueados (CDI/Selic diário não confiáveis; Ibovespa fora da SGS).

## Componentes (`core/benchmark/`)

| Módulo | Conteúdo | Status |
|---|---|---|
| `metrics.py` | CAGR, vol, Sharpe, Sortino, MaxDD, Ulcer, Recovery, Omega, ES, downside dev, alfa/beta (Jensen, HAC opcional), TE, IR, Treynor, capture ratios, `medir_tudo` | implementado + testado |
| `cdi.py` | curva CDI (composição diária, `(1+t)^(1/dias_ano)`), cenarios 90/100/105/110% + líquido, `verificar_serie_cdi` | implementado + testado; **dados bloqueados** |
| `ibov.py` | curva/métricas do índice a partir de série legítima; `carregar_ibov` falha explicitamente sem fonte | implementado + testado; **dados: SGS 7=404** |
| `buyhold.py` | Buy & Hold com custo, proventos (caixa/reinvestimento), patrimônio diário, reconciliação, sem dupla contabilização | implementado + testado |

## Benchmarks

- **CDI**: curva implementada; **BLOQUEADA** até fonte correta de CDI diário (SGS 12
  inconsistente ~4-5% vs ~14%). Cenários disponíveis na lógica.
- **Selic**: meta (432) disponível e correto; Selic efetivo diário (11) não confiável
  → referência de meta apenas; não é rentabilidade recebida.
- **Ibovespa**: motor pronto; **dados indisponíveis** (SGS 7 404) → fonte B3/provedor.
- **Buy & Hold**: implementado (preço; proventos via série explícita). Com dados reais
  e sem eventos/proventos corretidos, comparativo executado (CAMP-FBA).
- **Setoriais / carteiras de referência**: pendentes (índices oficiais ou carteiras
  transparente; evitar viés de sobrevivência).

## Critérios para "benchmark válido"

- Fonte legítima e licença de uso; cobertura temporal declarada; unidade/frequência
  corretas; PIT (vintages quando exigido); sem dupla contabilização de proventos;
  reconciliação patrimonial.

## Próximos

Obtiver fonte correta de CDI/Selic diário e Ibovespa; implementar setoriais e
carteiras (IG, ponderada, liquidez, risco, aleatória equivalente, rebalanceamento).
