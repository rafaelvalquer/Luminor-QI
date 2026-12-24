# FINANCIAL_RECONCILIATION.md — CA (ETAPA 23/25)

Apos confirmar evento: simular carteira com qtd antes/depois; verificar qtd*preco,
caixa, direitos, fracoes, patrimonio consolidado; divergencia nao explicada por
mercado/custos/tributacao/fracoes/evento -> invalidar. Testes de preservacao
(WEGE3 2x, SAPR4 3x, grupamento, bonus) e idempotencia/PIT ja implementados.
Sem confirmacao: nao ha ajuste, logo sem reconciliacao de CA a reportar.

| evento | qtd_ant | qtd_post | fator | valor_ant | valor_post | ok |
|---|---|---|---|---|---|---|