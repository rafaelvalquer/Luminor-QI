# CORPORATE_ACTIONS_CONSOLIDATED_REPORT.md — V7.4

## Executado
- Auditoria/deteccao (CAMP-CA-A): 20 ativos, 351 hipoteses;
  casos do plano confirmados como spikes (WEGE3 2021-04-28 F2 -50.7%;
  SAPR4 2020-03-30 F3 -65.45%; SBSP3 2026-04-29 F5 -80.2%; PSSA3 2008-03-31 F3 -66.5%;
  PETR4 2000-06-23 F10 -90%; PETR4 2005-09-01 F4 -75.2%; etc.). Todos PENDENTE.
- Modelo/registro idempotent/PIT (Decimal, statuses, fatores compostos, aplicacao
  sequencial idempotente) e reprocessamento RAW->adjusted com PIT/preservacao (18 testes).
- Deteccao com gating de fator comum (evita falsos positivos de movimentos de mercadocrito).

## Bloqueio
- Confirmacao documental (B3/CVM/companhias) indisponivel/verificada ->
  0 eventos CONFIRMADOS; sem ajuste em series de backtest; pesquisas usam preco bruto
  (contaminado) ate confirmacao.

## Decomposicao (-98.39% FBC 20 ativos)
- Ajuste hipotetico de 216 spikes Nao recupera
  a perda (delta -0.3%); dominante = custos/turnover e/ou comportamento da estrategia,
  nao os spikes. Ver STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md.

## Proximos
1) obter confirmacao documental -> CONFIRMADO -> reprocessar -> validar ->
reexecutar FBB/FBC/APM; 2) expandir coleta; 3) atualizacao incremental permanente.