# Corporate Actions Master Plan (V7.4)

## Objetivo
Corrigir integridade das séries históricas de ações B3 (COTAHIST bruto não incorpora
todos os eventos corporativos), sem inventar eventos e sem aplicar fatores não confirmados.

## Ordem de execução (do plano)
P0 auditar eventos extremos → P1 confirmar 5 ações iniciais → P2 evoluir CA Engine →
P3 corrigir OHLC/quantidades → P4 integrar ao MotorExecucao → P5 testes causalidade/
reconciliação → P6 corrigir 20 ativos → P7 reexecutar benchmarks → P8 FBB/FBC →
P9 APM → P10/P11 expandir 50/100/todos → P12 atualização incremental → P13 retomar pesquisas.

## Estado atual (V7.4)
- Auditoria/detecção executada (CAMP-CA-A): 351 hipóteses em 20 ativos, incluindo os
  casos do plano (WEGE3 2021-04-28 −50.7% F2; SAPR4 2020-03-30 −65.45% F3; SBSP3
  2026-04-29 −80.2% F5; PSSA3 2008-03-31 −66.5% F3 e 2021-10-21 −49.5%; PETR4
  2000-06-23 −90% F10 e 2005-09-01 −75.2% F4). Todos PENDENTE_CONFIRMACAO.
- Modelo de dados/registro idempotent/PIT (Decimal, statuses, fatores compostos,
  aplicação sequencial idempotente) implementado e testado (18 testes).
- Reprocessamento RAW→normalized→capital_adjusted com PIT e preservação implementado.
- **Bloqueio crítico**: confirmação documental (B3/CVM/companhias) não disponível/
  não verificada neste ambiente → nenhum evento confirmado; NÃO há aplicação de
  ajustes em séries de backtest. Séries de pesquisa seguem PREÇO BRUTO (contaminado
  por eventos) até confirmação.
- Decomposição da perda FBC (−98.9%): ajuste hipotético de spikes NÃO recupera a perda
  (delta −0.3%); dominante é custos/turnover e/ou comportamento da estratégia,
  não os spikes detectados.

## Proximos
1. Obter confirmação documental dos eventos (fonte legítima + licença) → registrar
   CONFIRMADO (fator, datas ex/com/efetiva, hash) → reprocessar → validar → reexecutar.
2. Expandir coleta 20→50→100→todos (respeitando limites de acesso).
3. Atualização incremental permanente (detectar republicações, reprocessar afetados).
4. Integrar eventos confirmados ao MotorExecucao/APM (quantidade, custo médio, stops/
   alvos escalados por fator, sem falso stop/tp por evento).
