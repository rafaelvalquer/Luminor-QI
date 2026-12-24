# ALPHA_RESEARCH.md — Alfa, beta e desempenho relativo (ETAPA 4 / P4)

Status: **motor implementado e testado**; aplicação inicial executada em CAMP-FBA
(com limitações de dados registradas).

## Métricas (`core/benchmark/metrics.py`)

- Alfa de Jensen / beta / R² via regressão de retornos excedentes (estratégia−rf ~ mercado−rf);
  alfa anualizado; t HAC (Newey-West) do alfa opcional.
- Excesso sobre benchmark (média), Tracking Error, Information Ratio.
- Sharpe, Sortino, Calmar(implícito via recovery), Treynor, Omega, MaxDD,
  Expected Shortfall (95%), Downside Deviation, Ulcer Index, Recovery Factor,
  Upside/Downside Capture.
- Não confundir excesso simples com alfa ajustado ao risco.

## Decomposição de resultados (ETAPA 4.15) — estrutura

A ser implementada/executada: exposição ao mercado, seleção, timing, alocação
setorial, ações→RF, proventos, remuneração de caixa, custos, slippage. Campo
`exposicao_media` já previsto em `camp_fba_bench.py`.

## CAMP-FBA (executado, 5 ativos 2021-2026, preço bruto)

| método | acc. | CAGR | Sharpe | MaxDD | alfa | beta |
|---|---|---|---|---|---|---|
| carteira iguais (proxy mercado) | ~0.000 | ~0.000 | 0.10 | -0.318 | 0 | 1.00 |
| estrategia exemplo momentum20/60+custos | -0.372 | -0.076 | -0.21 | -0.464 | -0.066 an. | 0.81 |
| B&H PETR4 | +0.438 | +0.063 | 0.35 | -0.431 | +0.0004 | 1.09 |

- Estratégia exemplo tem **alfa negativo** vs carteira iguais → negativo preservado.
- CDI/Ibovespa N/A (bloqueados/inauteis); proventos/eventos não aplicados (preço bruto).

## Limitações / próximos

- Dados: sem proventos/eventos corretidos, sem CDI/Ibovespa confiáveis → alpha
  parcial (preço apenas). Corrigir P0/P1 para alpha robusto.
- Implementar decomposição completa, eficiência de capital (exposição/ROC/giro),
  e comparar com alternativas de risco/exposição equivalentes.
