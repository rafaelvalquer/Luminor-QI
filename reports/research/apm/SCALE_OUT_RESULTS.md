# SCALE_OUT_RESULTS.md — CAMP-APM-B (comparacao politicas, paralelo)

Periodo 2021-2026; capital 100k; custos 0 (triage); MotorExecucao com gestor=.
Sinal: sempre long (entrada unica). Isolamento = mesma entrada/dados/custos;
varia apenas a politica de gestao. Percentuais sao HIPOTESES, nao definitivos.

| politica | ativos | acc medio | reconciliados | vendas parciais (total) |
|---|---|---|---|---|
| baseline_sem_gestao | 5 | -0.1711 | 5/5 | 0 |
| recovery_50 | 5 | -0.0083 | 5/5 | 3 |
| scaleout_50_3_6 | 5 | +0.0678 | 5/5 | 10 |
| trailing_5 | 5 | -0.7508 | 5/5 | 0 |
| trailing_breakeven | 5 | -0.7508 | 5/5 | 0 |
## Caveats e proximos passos
- Triage com custos=0, entrada sempre-long (1 compra), janela 2021-2026, sem OOS/sem
  proventos/eventos corretidos. Nao e homologacao.
- trailing_5 (-75%) e trailing_breakeven (igual) sugerem churn (sair e reentrar) e/ou
  stop muito apertado com entrada longa; identico entre as duas sugere que o break-even
  nao alterou a saida antes do trailing. Investigar turnover/custos e sequencia intra-bar
  (stop vs alvo no mesmo candle) na proxima iteracao; incluir custos e entrada mais realista.
- scaleout_50 (+6.8%) e a mais favoravel neste triage, com vendas parciais reconciliadas.
