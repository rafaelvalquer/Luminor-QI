# OLD_VS_NEW_RESULTS.md — Comparação obrigatória (P6/25)

Estratégias reexecutadas em 5 ativos (PETR4, VALE3, ITUB4, BBAS3, WEGE3), 2021-2026, preço bruto (sem proventos/eventos corretidos — bloqueio P3).

Cenários: **A** = metodologia antiga (look-ahead: sinal em T captura retorno de T; sem custos/caixa) — **INVÁLIDO para homologação**; **B** = correção isolada do look-ahead (execução T+1, sem custos/caixa); **C** = metodologia financeira integral corrigida (execução causal, custos+slipage, caixa remunerado no Meta Selic proxy, exposição uma vez, reconciliada).

| Estratégia | A (antigo) | B (causal) | C (integral) | A→B (look-ahead) | B→C (contábil/custos) | C alfa anual | C beta | C sharpe | C custos acum. | reconc. |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum_60 | +3.8612 | +0.0387 | -0.3263 | -3.8225 | -0.3649 | -0.0678 | 0.48 | -0.43 | 0.62 | True |
| momentum_risco_60 | +3.8253 | +0.0398 | -0.3253 | -3.7854 | -0.3651 | -0.0675 | 0.48 | -0.43 | 0.61 | True |
| sma_20_60 | -0.0683 | -0.1916 | -0.1900 | -0.1234 | +0.0017 | -0.0368 | 0.41 | -0.24 | 0.30 | True |
| reversao_20 | -0.9088 | +0.0818 | -0.6149 | +0.9906 | -0.6968 | -0.1626 | 0.49 | -1.14 | 0.88 | True |

## Leitura científica

- O resultado antigo (A) de ~+386% para momentum_60 estava **infado por look-ahead**; após causal-only (B) cai a ~+4%, e com custos/caixa/exposição integral (C) fica ~−33%. O '+296%/+927%' anterior é **inválido para homologação** (preservado aqui para auditoria).
- A→B quantifica o impacto do look-ahead; B→C o impacto de custos, remuneração de caixa e aplicação correta da exposição/reconciliação. Diferenças negativas em C indicam que a estrategia nao sobrevive a custos/caixa nesta janela.
- Todos com `reconciliado=True`; custos aplicados e reportados; sem dupla contabilizacao.
- Caveats: preço bruto (sem proventos/eventos), janela única 2021-2026, Meta Selic como proxy de caixa (não CDI/receita), Ibovespa/CDI diários indisponíveis/inauteis. Não homologar.