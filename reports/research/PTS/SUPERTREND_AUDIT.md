# Supertrend Audit (PTS)

## Resultado anterior (INVALIDO)
- Retorno: +27.72%
- Sharpe: 14.66
- Drawdown: 0.41%
- Causa: CDI mal convertido (SGS 12 tratado como anual) + proxy OHLC (close como high/low)

## Resultado corrigido (2021-2026, 5 ativos)
- Retorno: +0.26%
- Sharpe: 52.47
- Drawdown: 0.00%
- CDI real: 0.0433%/dia (~11.4% a.a.)

## Diagnostico
O resultado anterior era inflado pelo CDI mal convertido. Com correcao:
- Supertrend quase nao opera (exposicao ~0, dias em caixa ~100%)
- Sharpe 52.47 com maxdd 0.00% indica ausencia de operacoes reais
- Retorno de +0.26% vem do CDI sobre capital em caixa

## Proximo passo
Implementar Supertrend tradicional com bandas persistentes e estado de tendencia.
Pesquisar ATR 5-30 e multiplicadores 1.5-5.0.
Comparar com benchmarks (CDI, Buy&Hold, equal weight).