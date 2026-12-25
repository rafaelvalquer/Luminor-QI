# BENCHMARK_STRATS.md — CAMP-FBA (comparação estratégia vs referências)

Dados: COTAHIST (precos BRUTOS, sem proventos/eventos corretidos — bloqueio registrado em DATA_INTEGRITY.md).
CDI (SGS 12): disponivel como referencia de caixa via core.macro.cdi.

| metodo | retorno_accum | cagr | sharpe | max_dd | alfa | beta |
|---|---|---|---|---|---|---|
| carteira_iguais | +0.2039 | +0.0273 | 0.24 | -0.4467 | +0.000000 | 1.000 |
| estrategia_exemplo | +0.6958 | +0.0796 | 0.43 | -0.3745 | +0.000294 | 0.577 |
| bh_petr4 | +0.3541 | +0.0450 | 0.32 | -0.6336 | +0.000247 | 1.189 |

Nota: carteira_iguais retegoria mensal e proxy de mercado; bh_petr4 e buy&hold individual. Exposicao media da estrategia < 100% (cash nao remunerado neste script; usar CDI SGS 12 via core.macro.cdi para remuneracao).
