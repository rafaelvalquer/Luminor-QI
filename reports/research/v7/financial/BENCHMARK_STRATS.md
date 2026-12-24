# BENCHMARK_STRATS.md — CAMP-FBA (comparação estratégia vs referências)

Dados: COTAHIST (precos BRUTOS, sem proventos/eventos corretidos — bloqueio registrado em DATA_INTEGRITY.md).
Ibovespa/CDI: indisponiveis/inauteis neste ambiente -> N/A (nao inventados).

| metodo | retorno_accum | cagr | sharpe | max_dd | alfa | beta |
|---|---|---|---|---|---|---|
| carteira_iguais | -0.0002 | -0.0000 | 0.10 | -0.3183 | +0.000000 | 1.000 |
| estrategia_exemplo | -0.3718 | -0.0757 | -0.21 | -0.4643 | -0.000264 | 0.815 |
| bh_petr4 | +0.4379 | +0.0634 | 0.35 | -0.4308 | +0.000415 | 1.092 |

Nota: carteira_iguais retegoria mensal e proxy de mercado; bh_petr4 e buy&hold individual. Exposicao media da estrategia < 100% (cash nao remunerado — CDI bloqueado).
