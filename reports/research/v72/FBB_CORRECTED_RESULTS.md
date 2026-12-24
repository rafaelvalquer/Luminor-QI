# FBB_CORRECTED_RESULTS.md — CAMP-FBB corrigida (P6/23)

A = antigo (look-ahead: sinal em T captura retorno de T; sem custos/caixa) **INVALIDO para homeologacao**. B = correcao isolada do look-ahead (execucao T+1, sem custos/caixa). C = integral corrigida (execucao causal via backtest_causal, custos+slipage, caixa no CDI (serie SGS 12), exposicao uma vez, reconciliacao). Dados: preco bruto (sem proventos/eventos). CDI = taxa diaria anualizada (SGS 12), NAO e receita recebida (limitacao PIT documentada).

| estrategia | A_acc | B_acc | C_acc | C_sharpe | C_mdd | C_alfa_anual | C_beta | C_exp_media | C_custos | reconciliado |
|---|---|---|---|---|---|---|---|---|---|---|
| momentum_60 | +3.8612 | +0.0387 | -0.3280 | -0.44 | -0.4405 | -0.0682 | 0.48 | 0.52 | 0.6 | True |
| momentum_risco_60 | +3.8253 | +0.0398 | -0.3270 | -0.43 | -0.4397 | -0.0680 | 0.48 | 0.52 | 0.6 | True |
| sma_20_60 | -0.0683 | -0.1916 | -0.1921 | -0.24 | -0.2861 | -0.0373 | 0.41 | 0.49 | 0.3 | True |
| reversao_20 | -0.9088 | +0.0818 | -0.6160 | -1.14 | -0.6327 | -0.1631 | 0.49 | 0.49 | 0.9 | True |

Analise: A invalido por look-ahead; B isola o efeito causal; C acrescenta custos/caixa/exposicao/reconciliacao. A diferenca A-B = impacto do look-ahead; B-C = impacto da contabilidade/custos/caixa.
