# VALIDATION_CSCV_DSR.md — Validacao robusta (ETAPA 18)

Dados: preco bruto (sem proventos/eventos) — limitacao registrada.

- Estrategias (N=4): ['momentum_60', 'sma_20_60', 'reversao_20', 'mom_risco_60']
- Melhor por Sharpe: momentum_60 (Sharpe 2.31)
- DSR: sharpe=2.31, esperanca_max(N testadas)=1.05, DSR=31.17
- CSCV: combinacoes=1022, PBO~=0.000
- Stationary bootstrap Sharpe IC95: [2.02, 2.65]
- Sobrevive (DSR>0 e PBO<0.5)? True

Leitura: DSR penaliza por nº de tentativas; PBO/CSCV estima overfit; IC bootstrap incide incerteza do Sharpe. Todos com dados de preco bruto.

## Caveats (honestidade)
- N=4 estrategias testadas: o DSR e otimista (penalidade cresce com N); com N=50 o DSR ficaria muito menor (ver deflated_sharpe_ratio).
- Janela unica 2021-2026 (alta + Selic alta); sem OOS, proventos nem eventos corrigidos.
- PBO~0 com 4 estrategias e uma dominante e otimista; CSCV mais confiavel com N maior.
- Passar estes testes NAO implica homologacao; a validacao walk-forward purgada previa sinal borderline.
