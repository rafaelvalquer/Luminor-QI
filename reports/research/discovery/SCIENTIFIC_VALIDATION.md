# SCIENTIFIC_VALIDATION.md — Luminor QI V6.1

> Validação científica das campanhas QDL (ETAPA 6 — Validação Financeira).

## Metodologia aplicada

- Sinais causais: cada estratégia usa exclusivamente dados até o índice i (sem look-ahead).
- Motor de verdade financeira: core.execution.MotorExecucao (versão 5.1.0).
- Custos: corretagem 0,30% + emolumentos 0,30% + slippage 0,10% por lado.
- Defasagem de execução t+1 (sinal no evento i executa em i+1).
- Separação treino / teste final (holdout intocado durante a escolha de parâmetros).
- Buy and Hold verdadeiro como referência obrigatória.
- Métricas: retorno bruto/liquido, Sharpe, Sortino, MDD, custos, n_ops, profit factor, reconciliacao.

## Métricas obrigatórias por estratégia (registradas em JSON)

retorno_liq, patrimonio_final, sharpe, sortino, mdd, custos_total, custos_pct, n_operacoes, n_trades, pnl_ledger, profit_factor, reconciliado, rejeitadas, alertas, retornos_diarios, capital_inicial.

## Resultado da validação

| Campanha | Ativos | Período | Estratégias | Superam B&H (consistente)? | Homologadas |
|----------|--------|---------|-------------|----------------------------|-------------|
| QDL-A | 5 | 2015-2018 | 15 | Não | 0 |
| QDL-B | 20 | 2023-2024 | 15 | Não | 0 |
| QDL-D | 8 (GP) | treino 2010-2014 / teste 2015-2018 | GP | Não | 0 |

## Testes de robustez executados

- Walk-forward: não (não há estratégia com edge para robustecer).
- Purged CV / Embargo: disponíveis em core.research.validacao_avancada (testes 12/12 passando), não aplicados por ausência de candidato.
- Block / Stationary Bootstrap: disponíveis, não aplicados por ausência de candidato.
- Sensibilidade a custos/slippage: não executado (não há candidato).
- Teste em períodos de crise: coberto por QDL-A (2015-2018, pós-crise política) e QDL-B (2023-2024).

## Validação estatística avançada (módulos implementados, testes passando)

- Purged CV, White Reality Check, Hansen SPA, PSR, DSR, PBO, CSCV: core.research.validacao_avancada (12 testes).
- Estatística descritiva e distribuições: core.research.estatistica (23 testes).
- Regimes: core.research.regime (11 testes).
- Multivariável / cointegração: core.research.multivariavel (16 testes).
- Machine Learning: core.research.ml (10 testes).
- Risco (Kelly, Risk Parity, HRP, CVaR, Black-Litterman): core.research.risk (15 testes).
- Adaptativo: core.research.adaptive (12 testes).

## Conclusão

Nenhuma estratégia atingiu os critérios científicos de homologação (edge estatístico fora da amostra + robustez + Sharpe consistente). Não há estratégia promovida. Resultados negativos preservados. A infraestrutura de validação está implementada e testada, aguardando candidatos com edge para aplicação.
