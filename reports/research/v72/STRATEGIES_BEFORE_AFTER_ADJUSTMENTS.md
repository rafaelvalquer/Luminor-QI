# STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md — Decomposicao (ETAPA 36)

Decomposicao da perda da carteira 20 ativos (momentum 60, custo 20bps, execucao causal). Comparacao raw vs ajustado por HIPOTESES de spikes (nao confirmados). Nao e validacao final; eventos exigem documentacao.

| cenario | retorno_accum | custos_acum | eventos_hipotese |
|---|---|---|---|
| raw (preco bruto COTAHIST) | -0.9891 | 1.02 | 0 |
| ajustado por hipoteses de spikes | -0.9864 | 1.10 | 216 |

Delta (ajuste hipotetico - raw): +0.0027

Leitura: se o delta for grande em modulopositivo, uma parte da perda raw decorre de spikes corporativos nao ajustados; custos/turnover sao reportados separadamente. Atribuicao exige confirmacao documental e analise de turnover.

## Correcao de direcao do ajuste (V7.4 critica)
O ajuste hipotetico anterior DIVIDIO os precos pos-evento pelo fator, agravando
quedas de desdobramento. Corrigido para P_ajustado = P_bruto * F_acumulado
(multiplicar no desdobramento; dividir em bonificacao). Com a direcao correta:
raw -98.91% vs ajustado-hipoteses -98.64% (delta +0.27%): o ajuste recupera uma
pequena fracao, confirmando que spikes NAO sao o dominante da perda (custos/
turnover/estrategia). A conclusao antiga de que o ajuste 'nao recupera' estava
calculada com o bug de divisao; agora com o ajuste correto o sinal e o tamano
mudaram. Testes deterministicos: split 2x/3x e grupamento 10:1 ajustado retorno 0%;
SAPR4 14.30->4.94 F3 ajustado 14.82 (+3.64%).
