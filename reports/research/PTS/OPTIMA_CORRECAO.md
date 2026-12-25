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

Janelas: (2021-2024 → 2025) e (2022-2025 → 2026), com 25 trials por
estratégia/janela (reduzido de 50 por orçamento de tempo). Embargo de 3
meses entre treino e teste.

## Resultados walk-forward (25 trials/janela, 5 ativos)

| Estratégia | Janela | Treino | Teste | Ordens teste | Generaliza |
|---|---|---|---|---|---|
| sma_cross_adx | 2021-2024 → 2025 | +13,79% | +3,71% | 32 | sim |
| sma_cross_adx | 2022-2025 → 2026 | +20,35% | -14,13% | 24 | não |
| breakout | 2021-2024 → 2025 | -3,44% | +2,85% | 6 | sim (teste) |
| breakout | 2022-2025 → 2026 | -0,68% | -11,09% | 8 | não |
| turtle_trading | 2021-2024 → 2025 | +10,12% | -0,10% | 54 | neutro |
| turtle_trading | 2022-2025 → 2026 | +9,43% | +2,36% | 46 | sim |
| donchian_breakout | 2021-2024 → 2025 | -2,68% | +7,64% | 10 | sim (teste) |
| donchian_breakout | 2022-2025 → 2026 | +5,36% | -7,79% | 8 | não |

Parâmetros escolhidos por janela: sma 34/48/adx18.9 (janela 1) e
23/56/adx17.25 (janela 2); breakout 96 e 64; turtle 10/23 e 10/16;
donchian 61 e 71.

Leitura: 4 de 8 janelas com teste positivo, mas **nenhuma bate o CDI** e
nenhuma estratégia generaliza nas duas janelas. A seleção por janela não
produz um conjunto robusto: os melhores parâmetros trocam entre janelas e
volatilidade/custo dominam resultados com poucas ordens (6 a 54). O
walk-forward prova que o Optuna não está olhando para o teste, mas também
que a busca por 15-25 trials não encontra uma vantagem estatística
reproduzível.

## Validação fora da amostra — 20 ativos (parâmetros fixos)

Execução `scripts/camp_pts_por_acao_20.py`: 20 ativos, carteira única por ativo,
parâmetros otimizados no treino de 5 ativos (sma_cross_adx 34/48/18,9;
turtle 61/9; donchian 55; breakout 96; sma_cross 20/60). Não é otimização por
ativo; serve para verificar se a seleção se mantém fora dos 5 ativos do treino.

| Período | Estratégia | n | Positivas | Média | Mediana | MaxDD mediano |
|---|---|---|---|---|---|---|
| crise_2008 | breakout | 13 | 10 | +4,60% | +5,58% | 2,58% |
| crise_2008 | donchian_breakout | 13 | 9 | +4,04% | +4,39% | 6,01% |
| crise_2008 | sma_cross | 13 | 8 | +2,84% | +1,91% | 7,19% |
| crise_2008 | sma_cross_adx | 13 | 9 | +3,13% | +2,92% | 6,34% |
| crise_2008 | turtle_trading | 13 | 7 | -0,03% | +1,21% | 10,14% |
| pandemia_2020 | breakout | 20 | 7 | +1,05% | 0,00% | 0,21% |
| pandemia_2020 | donchian_breakout | 20 | 11 | +1,50% | +0,42% | 3,04% |
| pandemia_2020 | sma_cross | 20 | 15 | +2,57% | +1,34% | 2,89% |
| pandemia_2020 | sma_cross_adx | 20 | 11 | +1,36% | +0,45% | 3,48% |
| pandemia_2020 | turtle_trading | 20 | 15 | +3,04% | +1,39% | 4,33% |
| principal | breakout | 20 | 7 | -0,03% | -1,53% | 9,90% |
| principal | donchian_breakout | 20 | 8 | +0,68% | -2,83% | 10,07% |
| principal | sma_cross | 20 | 6 | +0,98% | -1,43% | 9,56% |
| principal | sma_cross_adx | 20 | 8 | +0,59% | -3,26% | 9,18% |
| principal | turtle_trading | 20 | 10 | +0,61% | -0,08% | 8,03% |

Leitura: nas janelas de crise/pandemia as médias são positivas, mas no período
principal (2021-2026) todas ficam próximas de zero, com mediana negativa em
quatro de cinco estratégias. O melhor ativo isolado é EMBR3 (+62,14% com
donchian 55, 6 ordens, MaxDD 11,65%), o que é sinal de concentração em um
ativo, não de vantagem robusta. Custos no JSON estão em reais sobre capital de
R$ 1M (drag típico < 1%); não explique a queda do período principal. A
expansão para 20 ativos não produz, com esses parâmetros fixos, uma vantagem
replicável — reforça a necessidade de multiobjetivo e de validação por janela.

## Limitações e próximos passos

- 25 trials/janela é orçamento pequeno; 100-1000 por janela é necessário para
  estabilidade do ótimo (16 workers quando disponível).
- Universo de 5 ativos: sem verificação de se a seleção se mantém em 20 (a
  validação fixa acima mostra perda de vantagem no principal).
- Janelas curtas (1 ano de teste) com 6-54 ordens: estatística fraca.
- Próximo: NSGA-II (retorno excedente, Sharpe, drawdown, custos, turnover e
  robustez por subperíodo) e expansão de trials por convergência, antes de
  promover qualquer estratégia.

## V7.5 — Correções de integridade (2026-12-25)

- Turtle: regra corrigida para `entry_w > exit_w` (20/10, 55/10 e 61/9 válidos;
  10/20 e 20/20 inválidos), aplicada em Optuna, NSGA-II e walk-forward.
- NSGA-II: 6 objetivos maximizados, incluindo `pior_subperiodo`; falha real
  (invalidos/execucao) devolve sentinel `[-1e3]*6`, enquanto `zero_ops` e valido
  com retorno 0; CDI treino acumulado por composição diária e Sharpe excedente
  alinhado por data (`datas_serie`).
- Motor: `ExecucaoConfig.data_inicio` purga operações antes da data
  (patrimônio/caixa continuam marcados); `ResultadoExecucao.datas_serie` populada;
  `MOTOR_VERSAO` 5.2.0.
- Warmup/purge: `carregar_series_warmup` aceita ano ou data, carrega 250 dias e
  devolve `data_inicio`; walk-forward usa embargo de 3 meses (`split_com_embargo`)
  e teste efetivo a partir de 31/03/2025 e 31/03/2026, com 250 dias de warmup.
- Objetivo Optuna no walk-forward passou a ser excesso sobre CDI acumulado no
  treino; o JSON registra `treino` (retorno), `treino_excesso` e `cdi_treino_acumulado`.
- Testes: `tests/test_pts_correcoes.py` (13) cobre turtle, CDI acumulado/data/NaN,
  Sharpe, embargo, sentinel, zero_ops vs falha e purgamento. Suite: 796 passed, 4 failed apenas
  PostgreSQL offline (esperado).
- Jobs: NSGA-II 80 trials e walk-forward 25 trials/janela refeitos com as correções;
  resultados fora da amostra serão registrados antes de qualquer promoção.

## V7.5.1 — Walk-forward final 25 trials/janela (corrigido) — 2026-12-25

Reexecutado com o objetivo de excesso sobre CDI acumulado no treino, embargo de
3 meses e warmup de 250 dias. 8/8 execuções ok; teste positivo em 4/8
(sma 2025, breakout 2025, turtle 2025, donchian 2025). Nenhum ponto bate o CDI:
8/8 `treino_excesso` negativo e 8/8 `excesso_teste_vs_cdi` negativo.

| Estratégia | Janela | Treino | Treino exc. | Teste | Ordens | Excesso vs CDI | Generaliza |
|---|---|---:|---:|---:|---:|---:|---|
| sma_cross_adx | 2021-2024 → 2025 | +13,79% | -22,64% | +2,995% | 32 | -9,909% | sim (teste) |
| sma_cross_adx | 2022-2025 → 2026 | +20,35% | -25,27% | -14,002% | 22 | -24,398% | não |
| breakout | 2021-2024 → 2025 | -3,44% | -34,36% | +3,296% | 6 | -9,646% | sim (teste) |
| breakout | 2022-2025 → 2026 | -0,68% | -38,33% | -11,087% | 8 | -21,835% | não |
| turtle_trading | 2021-2024 → 2025 | +14,13% | -22,41% | +3,381% | 38 | -9,572% | sim (teste) |
| turtle_trading | 2022-2025 → 2026 | +13,81% | -29,33% | -5,915% | 38 | -17,289% | não |
| donchian_breakout | 2021-2024 → 2025 | -2,68% | -33,84% | +7,640% | 10 | -5,847% | sim (teste) |
| donchian_breakout | 2022-2025 → 2026 | +5,36% | -34,58% | -12,119% | 10 | -22,743% | não |

CDI acumulado: 47,09% (2021-2024), 61,04% (2022-2025), 14,32% (2025) e
13,75% (2026). Parâmetros: sma 34/48/18,9 e 23/56/17,25; breakout 96 e 64;
turtle 61/9 e 75/10; donchian 61 e 71. O teste de 2025 tem 4 resultados
positivos, mas todos abaixo do CDI; a janela 2026 é negativa em todas as
estratégias. A busca de 25 trials não encontrou nenhum conjunto que bata o CDI
nem no treino (todos os `treino_excesso` são negativos), o que reforça a
necessidade de mais trials e de validação multiobjetivo. Este registro
substitui a tabela V7.4 para fins de leitura atual; a tabela antiga permanece
para auditoria (objetivo/embargo anteriores).

## V7.5.2 — NSGA-II 80 trials e avaliação 5+20 ativos — 2026-12-25

NSGA-II com 80 trials por estratégia no treino 2021-2024 e avaliação fora da
amostra em 2025-2026 (5 ativos) e 2021-2026 (20 ativos), com CDI acumulado
de referência. O avaliador filtra sentinelas, turtle inválido e duplicatas por
parâmetros, e limita a 8 pontos por estratégia (32 no total). Todos os pontos
terminaram `ok`; o principal teve 20/20 ativos em todos.

| Estratégia | Pareto único | Máx. excesso treino | Positivas 5 ativos | Média 5 ativos | Positivas 20 ativos | Média 20 ativos | Mediana 20 ativos |
|---|---:|---:|---:|---:|---:|---:|---:|
| sma_cross_adx | 42 | -33,31% | 0/8 | -3,870% | 4-10/20 | -0,426% a +1,496% | -2,929% a +0,319% |
| breakout | 33 | -50,54% | 0/8 | -2,698% | 5-6/20 | +0,345% a +0,509% | -1,763% a -1,089% |
| turtle_trading | 29 | -33,99% | 8/8 | +7,010% | 8-10/20 | +0,564% a +1,183% | -1,860% a +1,226% |
| donchian_breakout | 20 | -42,48% | 6/8 | +3,344% | 4-9/20 | +0,235% a +1,479% | -3,456% a -0,286% |

CDI acumulado: 30,0455% (2025-2026) e 91,2903% (2021-2026). Nenhum dos 32
pontos bate o CDI. Melhor teste 5 ativos: donchian 13 (+9,9854%; 20 ativos
+0,6281%, 8/20) e turtle 37/9 (+8,2475%; 20 ativos +0,5777%, 10/20). Melhor
média 20 ativos: donchian 36 (+1,4792%; teste -4,3013%, 4/20) e turtle
65/11 (+1,1825%; teste +7,9101%, 10/20). A melhor média de 20 ativos não tem
o melhor teste, e a melhor combinação de teste e 20 ativos não aparece na
frente; isso é mais um sinal de que a escolha por 25/80 trials não é robusta.

Ressalvas: breakout 91-99 tem teste5 idêntico (-2,6983%) porque os sinais de
2025-2026 são idênticos; o principal de 20 ativos separa 91/92/93 (6/20) de
96/97/98/99 (5/20). Turtle 39/14 e 95/14 têm trades/retornos idênticos no
período (os sinais diferem, mas as operações não), o que é insensibilidade
do período, não erro do pipeline. O avaliador manteve os pontos distintos.

Não houve promoção. Próximo: 100/500/1000 trials/janela, otimização nos 20
ativos e novas sementes; só registrar promoção após evidência estável e fora
da amostra.

## V7.5.3 — orçamento progressivo 15/100/500/1000 com 16 workers — 2026-12-25

Implementação: `_tune_parallel` em `scripts/camp_pts_optima.py` e o runner
`scripts/camp_pts_ambiente.py` (opções `--workers`, `--levels`, `--strategies`,
`--out`, `--resume`). O pai propõe lotes de 16 trials com `study.ask()`,
envia os parâmetros para um `ProcessPoolExecutor` e registra os resultados em
ordem de número de trial, preservando o TPE e contornando o bloqueio por GIL
de threads. A seleção de parâmetros usa apenas o treino 2021-2024; o teste
2025-2026 é executado após a otimização e não entra na escolha. O resultado
tem 16 linhas (4 estratégias x 4 níveis), todas `status=ok`, sem erros.

Retorno da estratégia (treino/teste, não excesso sobre CDI):

| Estratégia | 15 | 100 | 500 | 1000 |
|---|---|---|---|---|
| sma_cross_adx | +13,79% / -0,86% | +16,58% / -3,26% | +21,78% / -9,45% | +24,58% / -8,30% |
| breakout | -3,44% / -3,46% | -3,44% / -3,46% | -3,44% / -3,46% | -3,44% / -3,46% |
| turtle_trading | +13,11% / +12,24% | +15,34% / +10,15% | +16,75% / +11,81% | +16,75% / +11,81% |
| donchian_breakout | +4,61% / +7,81% | +4,61% / +7,81% | +4,61% / +7,81% | +4,61% / +7,81% |

Parâmetros escolhidos: sma 34/48/18,90 → 43/48/17,17 → 36/43/16,94 →
40/45/16,34; breakout window 96 em todos; turtle 65/11 → 86/10 → 85/11 →
85/11; donchian window 11 em todos. Ordens no teste: sma 60/78/76/90,
breakout 12 em todos, turtle 72/74/68/68, donchian 90 em todos.

Leitura: aumentar trials melhora o treino de sma (+13,79%→+24,58%) e de
turtle (+13,11%→+16,75%), mas o teste de sma piora em relação a 15/100
(-0,86%/-3,26%) e não recupera em 1000 (-8,30%); o teste de turtle é melhor
em 15 (+12,24%) e fica em +11,81% em 500/1000. Breakout e donchian são
idênticos em todos os níveis (mesmos parâmetros e ordens), o que indica
convergência ao mesmo ótimo e ausência de ganho extra fora da amostra;
não é falha de execução, mas também não evidencia robustez ao orçamento.
8/16 linhas têm teste positivo (turtle e donchian em todos os níveis);
sma/breakout 0/4. Nenhum ponto bate CDI; esta rodada não calcula excesso
sobre CDI (a referência está em V7.5.1/V7.5.2).

Ressalvas: a comparação é entre estudos separados com semente 42 e o mesmo
parquet de treino/teste; o paralelismo propõe em lotes de 16, então a
ordem de sugestões difere de uma execução sequencial, mas o resultado é
reproduzível para um número fixo de workers. Breakout e donchian idênticos
podem refletir ótimo global ou paisagem plana; os 1000 trials terminaram
sem erro e o melhor permaneceu o mesmo. Não houve promoção.

Validação: suite completa 802 passed / 4 failed (PostgreSQL offline,
esperado); `tests/test_pts_parallel.py` 4 passed. Próximo: otimização nos
20 ativos, novas sementes e walk-forward com 1000 trials antes de
qualquer promoção.


## V7.5.4 — 20 ativos, 30 trials x 3 sementes

- Treino 2021-2024 (20 ativos), teste intocado 2025-2026, principal 2021-2026
  com warmup 250 dias. CDI acumulado: treino 47,0949%, teste 30,0455%,
  principal 91,2903%. Seleção apenas por excesso sobre CDI no treino.
- Melhor por treino: sma seed 43 28/57/39,02 (+64,28% treino, excesso +17,18%;
  teste -1,02%, excesso -0,3106; principal +3,44%, excesso -0,8785). breakout
  seed 43 window 12 (+39,05% treino, excesso -8,05%; teste +0,14%; principal
  +25,85%). turtle seed 44 42/33 (+41,14%, excesso -5,96%; teste +8,29%;
  principal +33,80%). donchian seed 42 window 32 (+46,18%, excesso -0,91%;
  teste +7,82%; principal +37,66%).
- Per ativo: sma 8/20 positivos, média -1,50%; breakout 9/20, média -0,48%;
  turtle 10/20, média -0,92%; donchian 9/20, média -1,04%. Principal 20:
  sma 10/20 (+3,59%), breakout 9/20 (+2,39%), turtle 4/20 (+1,36%),
  donchian 3/20 (+1,39%); medianas próximas de zero em todos.
- Sensibilidade a semente alta: sma treino +32,28% a +64,28% e teste -10,36%
  a -1,02%; donchian +37,92% a +46,18% e teste +7,82% a +8,85%; turtle
  +34,40% a +41,14% e teste +6,11% a +8,29%. Sem estabilidade.
- Nenhum ponto bate CDI em teste ou principal; nenhum ponto promovido.
- Validação: suite 802 passed / 4 failed (PostgreSQL offline, esperado).
