# STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md — Decomposicao (ETAPA 36)

Decomposicao da perda da carteira 20 ativos (momentum 60, custo 20bps, execucao causal). Comparacao raw vs ajustado por HIPOTESES de spikes (nao confirmados). Nao e validacao final; eventos exigem documentacao.

| cenario | retorno_accum | custos_acum | eventos_hipotese |
|---|---|---|---|
| raw (preco bruto COTAHIST) | -0.9891 | 1.02 | 0 |
| ajustado por hipoteses de spikes | -0.9920 | 0.94 | 216 |

Delta (ajuste hipotetico - raw): -0.0029

Leitura: se o delta for grande em modulopositivo, uma parte da perda raw decorre de spikes corporativos nao ajustados; custos/turnover sao reportados separadamente. Atribuicao exige confirmacao documental e analise de turnover.

## Interpretacao (P36) — decomposicao da perda
- Raw (preco bruto): -98.91%. Ajustado por 216 HIPOTESES de spikes: -99.20% (delta -0.29%).
- **O ajuste hipotetico de spikes NAO recupera a perda**: os spikes detectados nao sao a causa dominante.
- Custos acum (soma de drag diario): ~1.02 (raw) — extremo, indicando TURNOVER muito alto
  (momentum diario sobre 20 ativos com 20bps). A perda e dominada por custos/turnover e/ou
  comportamento real da estrategia, NAO por eventos corporativos (no periodo 2018-2026, 20 ativos).
- Ressalva: soma de custos diarios nao e igual a drag composto; e a perda composto ja reflete
  custos. A decomposicao exige cuidado: parte do 'delta' e interacao. Confirmar eventos e
  medir turnover/custo por periodo antes de atribuir causa. Nao inventar eventos.
