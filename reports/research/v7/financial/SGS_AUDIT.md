# SGS_AUDIT.md — Auditoria das séries SGS (Banco Central do Brasil)

ETAPA 1.3 / P1 do plano V7.1. Objetivo: corrigir identificação, unidade,
frequência e uso das séries macroeconômicas, **especialmente o erro que
identificava a série 432 como CDI** (432 é a **Meta Selic**, em % a.a., não CDI).

Metodologia: cada código foi confirmado na documentação oficial do BCB e por
verificação direta de dados (cobertura, faixa de valores, hash). Não se usou
apenas plausibilidade numérica: a **identidade foi checada contra a semântica
da série** (taxa diária vs taxa anualizada vs índice mensal) e contra a
documentação oficial.

## Tabela de séries (correta)

| Código SGS | Nome oficial | Unidade | Frequência | Uso no projeto |
|---|---|---|---|---|
| 7 | Ibovespa | — | diária | **NÃO disponível na API SGS (404)**; usar B3/fonte dedicada |
| 11 | Selic diária (taxa efetiva) | % a.a. | diária | macro_selic_nivel, macro_selic_vol |
| 12 | CDI diário | % a.a. | diária | macro_cdi_nivel (taxa diária real) |
| 432 | **Meta Selic** | % a.a. | mensal/step | macro_meta_selic_nivel (variável macro, **não** rentabilidade recebida) |
| 433 | IPCA | % | mensal | inflação |
| 189 | IGP-M | % | mensal | inflação/ajustes |
| 7478 | IPCA-15 | % | mensal | inflação |

**Correção crítica:** o código anterior usava `432` como "CDI diário". 432 é a
**Meta Selic** (% a.a., série que vale ~2%→15%), não a CDI. O CDI diário é a
série **12**. A meta Selic **não** deve ser tratada como rentabilidade efetivamente
recebida nem como taxa diária de CDI.

## Cobertura e hash (dados 2015-2026)

Gerados em 2026-12-24 via `api.bcb.gov.br/dados/serie/bcdata.sgs.<code>/dados`
(chunk por ano, cache em `data/macro/bcb_sgs/`). Hash SHA-256 dos dados brutos
(representação `[[data,valor],...]` compacta), truncado em 32 hex chars.

| Código | n | Primeiro | Último | Min | Max | sha256 (prefixo) |
|---|---|---|---|---|---|---|
| 11 (Selic diária) | 3004 | 2015-01-02 | 2026-12-23 | 0.007469 | 0.055131 | f098f720c2a170ca |
| 12 (CDI diário) | 3004 | 2015-01-02 | 2026-12-23 | 0.007469 | 0.055131 | f325ba78ae0c0c25 |
| 432 (Meta Selic) | 4383 | 2015-01-01 | 2026-12-31 | 2.0 | 15.0 | 18e10ac1b79233f7 |
| 433 (IPCA mensal) | 143 | 2015-01-01 | 2026-11-01 | -0.68 | 1.62 | 1b95f67eda86364e |
| 189 (IGP-M mensal) | 143 | 2015-01-01 | 2026-11-01 | -1.93 | 4.34 | 5309141b0bad7092 |
| 7478 (IPCA-15 mensal) | 144 | 2015-01-01 | 2026-12-01 | -0.73 | 1.73 | 0931a72597558b04 |

Observações:
- 11 e 12 têm a mesma cobertura/faixa (CDI ≈ Selic quando sem spread), mas
  **hashes distintos** → séries distintas, não redundantes.
- 432 tem cobertura diária mas é a **Meta Selic em % a.a.** (valores 2→15),
  frequência efetiva de passo mensal/anual. Não usar como taxa diária de CDI.
- Séries mensais (433/189/7478) têm ~12 pontos/ano (143–144 em 12 anos).

## Unidades e conversões (erros a evitar)

- **Taxa anualizada (% a.a.) ≠ taxa diária.** Para capitalização diária, usar
  a taxa diária efetiva; não elevar erroneamente ou dividir sem juros compostos.
  O CDI diário (12) é informado como % a.a. diário (composição diária). Ao
  construir a curva patrimonial, respeitar a composição diária oficial.
- **Meta Selic (432)** é referência de política, não retorno. Não somar/caçar
  como CDI nem como rentabilidade de carteira.
- Séries mensais não devem ser tratadas como diárias (reindex/ffill explícito,
  com registro de que o valor é mensal).

## Point-in-time e revisões

- A API SGS retorna o **valor mais recente por data de referência** (sem vintages
  históricos). Portanto **não** é PIT estrito: valores podem ser revisados.
  Para validação PIT estrita, exigir histórico de vintages (não disponível aqui);
  registrar essa limitação e usar macro em contexto/regime, não em sinal PIT estrito.
- Registrar data de referência (campo `data`) e data de disponibilidade quando
  conhecida; a API não expõe vintages — documentado.

## Testes

`tests/test_fator_validacao.py::test_identificacao_sgs` e
`test_sgs_identificacao_api_real_tolerante` verificam a semântica; o mapeamento
canônico vive em `core/macro/client.py:SERIES` e em
`core/research/fator_validacao.py:SGS_SERIES`. Adicionar teste explícito do
mapeamento correto (12=CDI, 432=Meta, 11=Selic) para impedir regressão.

## Bloqueios/limitações

- Série 7 (Ibovespa) indisponível na SGS (404): benchmark Ibovespa precisa de
  fonte B3/histórico dedicado (não inventado).
- Sem vintages SGS → limite PIT estrito documentado.
