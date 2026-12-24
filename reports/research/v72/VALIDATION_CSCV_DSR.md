# VALIDATION_CSCV_DSR.md — Validacao robusta (ETAPA 18)

Dados: preco bruto (sem proventos/eventos) — limitacao registrada.

- Estrategias (N=4): ['momentum_60', 'sma_20_60', 'reversao_20', 'mom_risco_60']
- Melhor por Sharpe: momentum_60 (Sharpe 2.31)
- DSR: sharpe_anual=2.31, esperanca_max(N testadas)=0.03, DSR_prob=1.0000 (skew=0.56, kurt=10.36)
- CSCV: combinacoes=252, PBO=0.000, logit_medio=1.099
- Stationary bootstrap Sharpe IC95: [2.02, 2.65]
- Sobrevive (DSR>0 e PBO<0.5)? True

Leitura: DSR penaliza por nº de tentativas; PBO/CSCV estima overfit; IC bootstrap incide incerteza do Sharpe. Todos com dados de preco bruto.

## Caveats e universo efetivo de hipoteses
- N=4 estrategias neste teste; o laboratorio avaliou MUITAS mais (milhares em campanhas
  anteriores). O DSR deve usar o UNIVERSO EFETIVO de hipoteses testadas, nao so as 4.
  Com N=500 o DSR_prob desaba (ver tests). Registramos N=4 aqui apenas por transparencia.
- Janela unica 2021-2026 (alta + Selic alta); preco bruto (sem proventos/eventos);
  sem split OOS. Passar DSR/PBO/bootstrap NAO implica homologacao.
- CSCV com 4 estrategias e uma dominante e otimista (PBO~0); confiavel com N maior.
