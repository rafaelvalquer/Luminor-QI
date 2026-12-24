# Campanha QDL-D — Evolução Matemática (V6.1)

Gerado em: 2026-12-23T22:02:00.832053
Treino: 2010-2014 | Teste: 2015-2018
Ativos: ITUB4, WEGE3, PETR4, VALE3, BBAS3, BBDC4, ABEV3

## Resultado por ativo (teste final holdout)

| Ativo | Corr Treino | Expressão | Retorno Teste | Sharpe | Ops | MDD | Buy&Hold | vs B&H |
|-------|-------------|-----------|---------------|--------|-----|-----|----------|--------|
| ITUB4 | 0.1020 | abs((-0.093 min ret)) | 0.0004 | 0.04 | 2 | 0.0540 | 0.0494 | abaixo |
| WEGE3 | -0.0725 | (sqrt(ret) div ret) | -0.3144 | -2.90 | 502 | 0.3125 | -0.4353 | SUPERA |
| PETR4 | -0.0420 | vol | 0.1541 | 0.53 | 2 | 0.1229 | 1.4231 | abaixo |
| VALE3 | 0.0422 | ret | -0.2897 | -2.30 | 480 | 0.2899 | 1.3966 | abaixo |
| BBAS3 | 0.0820 | ret | -0.2693 | -2.17 | 488 | 0.2711 | 1.0525 | abaixo |
| BBDC4 | 0.0428 | vol | 0.0090 | 0.11 | 2 | 0.0606 | 0.1268 | abaixo |
| ABEV3 | 0.0680 | log(ret) | 0.0000 | 0.00 | 0 | 0.0000 | -0.0394 | SUPERA |

## Conclusão
- Programação genética descobre expressões correlacionadas no treino, mas
  a generalização fora da amostra permanece desafiadora.
- Nenhuma expressão GP homologada nesta campanha.
