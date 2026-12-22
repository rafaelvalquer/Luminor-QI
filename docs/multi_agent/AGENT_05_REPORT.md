# AGENT_05_REPORT.md — Market Regime (em preparação)

## Escopo
- Detecção causal de regimes (tendência, volatilidade, lateral, estresse, recuperação).
- Métodos: z-score, vol realizada, CUSUM, HMM, clustering.

## Estado
- Implementado: `classificar_regime` causal com z-score de volatilidade e SMA causal.
- Testes: 5 passando (alta/baixa, volatilidade, vazio, ausência de look-ahead no primeiro candle).

## Pendências
- CUSUM/HMM/clustering avançado e comparação com baseline simples.

## Pendências
- Engine causal com walk-forward e seeds reproduzíveis.
- Baseline simples vs complexo com critério de benefício mensurável.