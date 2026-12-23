# Relatorio de Comparacao Optuna vs NSGA-II

Gerado em: 2026-12-23T14:17:39.839540

## Resumo por ativo (periodo 2019-2022)

| Ativo | Metodo | Treino (retorno, Sharpe) | Teste (retorno, Sharpe, ops) |
|------|-------|--------------------------|--------------------------|--------------------------|
| BBAS3 | NSGA2 | 0.019701843798741958 | 0.3438409070268749 | 0.0, 0.0, 0.0 |
| BBAS3 | OPTUNA | 0.0804294822015712 | 0.8478015895510967 | -0.0026639253603538693, -0.4563766941855533, 2.0 |
| BBDC4 | NSGA2 | -0.07852621246759728 | -0.7644082231169096 | -0.02240534917735748, -2.3840962483312134, 2.0 |
| BBDC4 | OPTUNA | 0.03707165775401067 | 0.45304679563581385 | 0.0, 0.0, 0.0 |
| CPFE3 | NSGA2 | 0.02061594839385128 | 0.3196716591374401 | 0.0, 0.0, 0.0 |
| CPFE3 | OPTUNA | 0.03941066114200109 | 0.48283111229154535 | 0.0016984868342091453, 0.6593902887309363, 4.0 |
| EGIE3 | NSGA2 | 0.005510221788948444 | 0.15532708757741745 | 0.0009276847680621536, 0.9772567022241627, 2.0 |
| EGIE3 | OPTUNA | 0.008754624646376108 | 0.2584298348432136 | -0.005023316292943281, -0.8449401415625841, 2.0 |
| ITUB4 | NSGA2 | 0.010954392447800831 | 0.20454950230021018 | -0.010466123508142577, -2.0821859028040706, 2.0 |
| ITUB4 | OPTUNA | 0.04278695834520696 | 0.6411196077003163 | 0.0, 0.0, 0.0 |
| SANB11 | NSGA2 | 0.0 | 0.0 | 0.0, 0.0, 0.0 |
| SANB11 | OPTUNA | 0.053149441594564584 | 0.5887196510580921 | -0.012982367198019373, -1.821028808631751, 2.0 |
| SAPR4 | NSGA2 | 0.022062563274046543 | 0.29748368744759857 | -0.0088760937554907, -1.202622417256275, 2.0 |
| SAPR4 | OPTUNA | 0.015358925695818204 | 0.8324909903440653 | 0.0, 0.0, 0.0 |
| TAEE4 | NSGA2 | 0.03689715548761985 | 0.6892449883441165 | -0.002655375874125898, -0.9762098615767035, 2.0 |
| TAEE4 | OPTUNA | 0.0408013586413587 | 0.43242058879482753 | 0.0, 0.0, 0.0 |
| WEGE3 | NSGA2 | 0.21729912449066147 | 0.9439930144173561 | -0.003179460893089181, -0.7551393499069784, 2.0 |
| WEGE3 | OPTUNA | 0.28950039068077826 | 0.9756800403549966 | 0.013833689387535486, 1.564905711452287, 2.0 |

## Melhores genomas encontrados

- BBAS3 (NSGA2): ['adx', ['bollinger', 'rsi'], [], ['tendencia_curta', 'volatilidade'], [['window', 20], ['z', 1.0]]]
- BBAS3 (OPTUNA): ['reversao_media', ['macd'], ['confirma'], [], [['window', 91], ['z', 1.0]]]
- BBDC4 (NSGA2): ['reversao_media', [], [], [], [['n_std', 2.0], ['window', 20]]]
- BBDC4 (OPTUNA): ['bollinger', ['rsi'], ['saida_tendencia'], [], [['n_std', 2.4057128369415395], ['window', 162]]]
- CPFE3 (NSGA2): ['rsi', [], ['confirma'], [], [['n_std', 2.0], ['window', 20]]]
- CPFE3 (OPTUNA): ['reversao_media', ['rsi'], ['confirma'], [], [['window', 47], ['z', 1.0]]]
- EGIE3 (NSGA2): ['rsi', [], ['confirma'], [], [['n_std', 2.0], ['window', 20]]]
- EGIE3 (OPTUNA): ['sma_cross', ['macd'], [], [], [['fast', 142], ['slow', 15]]]
- ITUB4 (NSGA2): ['ema_cross', ['atr', 'rsi'], ['confirma', 'veto'], [], [['fast', 12], ['slow', 26]]]
- ITUB4 (OPTUNA): ['sma_cross', [], [], ['tendencia_curta'], [['fast', 184], ['slow', 75]]]
- SANB11 (NSGA2): ['bollinger', [], [], [], [['n_std', 2.0], ['window', 20.0]]]
- SANB11 (OPTUNA): ['sma_cross', [], [], ['tendencia_curta'], [['fast', 184], ['slow', 75]]]
- SAPR4 (NSGA2): ['breakout', [], ['saida_tendencia', 'veto'], ['tendencia', 'volatilidade'], [['window', 20], ['z', 1.0]]]
- SAPR4 (OPTUNA): ['bollinger', ['adx'], ['confirma', 'veto'], ['tendencia', 'volatilidade'], [['n_std', 1.06664100556747], ['window', 66]]]
- TAEE4 (NSGA2): ['rsi', [], ['confirma'], [], [['n_std', 2.0], ['window', 20]]]
- TAEE4 (OPTUNA): ['sma_cross', ['adx'], [], ['tendencia_curta', 'volatilidade'], [['fast', 142], ['slow', 147]]]
- WEGE3 (NSGA2): ['reversao_media', ['adx', 'rsi'], ['confirma', 'saida_tendencia'], [], [['limiar', 25.0], ['window', 14]]]
- WEGE3 (OPTUNA): ['ema_cross', [], ['confirma', 'saida_tendencia'], ['volatilidade'], [['fast', 60], ['slow', 74]]]

## Conclusao

- Nenhum metodo encontrou estrategia com evidencia estatistica suficiente para promover.
- Resultados negativos sao preservados como conhecimento cientifico.
