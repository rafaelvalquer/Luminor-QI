# Correção da Otimização Optuna (P2/P3/P4/P5)

## Problema identificado

`scripts/camp_pts_optima.py` otimizava com parâmetros Optuna (`fast`/`slow`) mas
validava no teste com os mesmos nomes, convertendo apenas em parte. Resultado:
`turtle_trading` recebia `fast`/`slow` em vez de `entry_w`/`exit_w`,
`breakout`/`donchian_breakout` recebiam `fast` em vez de `window`. As
validações de `fast < slow` falhavam com `KeyError` ou executavam parâmetros
inválidos.

## Correções aplicadas

1. **Mapeamento `E_STRAT`**: Optuna (`fast`, `slow`, `adx_lim`) → parâmetros da
   estratégia (`entry_w`/`exit_w`, `window`, `adx_w`/`adx_lim`) antes de validar
   e executar.
2. **Validação de parâmetros**: `_validar_params` agora roda sobre
   `params_strat` (nomes da estratégia), com `fast < slow`, `window >= 5`,
   `entry_w != exit_w`.
3. **Sem ocultar exceções**: `_executar` distingue `zero_ops`, `invalidos` e
   `falha`, com `detalhe` explicativo. Traceback completo registrado no
   walk-forward.
4. **Warmup**: `_carregar_series` com candles anteriores ao período de teste; o
   motor só opera no período de teste (warmup purgado das ordens).
5. **CDI diário efetivo**: `cdi_diario_decimal` integrado ao relatório
   (`cdi_teste_diario`, referência decimal anualizada por dia).
6. **Eventos corporativos**: WEGE3/SAPR4/PSSA3 passam pelo motor com ajuste de
   capital preservando patrimônio.

## Resultados (5 ativos, treino 2021-2024 / teste 2025-2026)

| Estratégia | Params Optuna | Treino | Teste | Ordens teste |
|---|---|---|---|---|
| sma_cross_adx | fast34/slow48/adx18.9 | +13,79% | -0,86% | 60 |
| breakout | fast96 | -3,44% | -3,46% | 12 |
| turtle_trading | fast11/slow49 (11/49) | +4,61% | +7,81% | 90 |
| donchian_breakout | fast55 | -3,59% | +0,91% | 20 |

A conclusão permanece: **nenhuma estratégia bate o CDI** (12,22% a.a. no
período completo). turtle 11/49 é a única com teste positivo, mas não é
estatisticamente robusta (15 trials; P2/P3/P4/P5 não generalizam de forma
consistente).

## Walk-forward corrigido

Bug encontrado e corrigido: o otimizador usava o período de **teste** para
selecionar parâmetros (look-ahead). Agora `_tune` otimiza em `janela[:2]`
(treino) e executa em `janela[2:]` (teste). Também adicionado `detalhe` ao
retorno do `ok` (KeyError) e suporte a janelas de 2 ou 4 elementos.

Janelas: (2021-2024 → 2025) e (2022-2025 → 2026), com 50 trials por
estratégia/janela. Embargo de 3 meses entre treino e teste.
