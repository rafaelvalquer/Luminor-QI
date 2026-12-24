# DATA_COVERAGE.md — Cobertura de dados (V7)

> Registra cobertura REAL por fonte, com distinção de disponibilidade e licença.
> Não inventa dados.

## Preços (COTAHIST) — disponível
- 20 ativos (lista no plano), séries diárias 2000–2026 (com variações).
- Usado em fatores de preço no CAMP-B (momentum/low-vol).

## Macro (BCB SGS) — disponível (API)
- Selic (11), CDI (432) — fetch real; IGP-M (433)/IPCA a validar.
- Limitação: sem vintages (só valor mais recente por data de referência) →
  ressalva para PIT estrito (`limiacao_vintages`).

## Fundamentais (CVM) — BLOQUEADO nesta execução
- CAD/DFP/ITR/FRE/IPE: endpoints consultados retornaram 404 / não confirmados.
- Sem dados reais. Motor/schema/PIT implementados e prontos.
- Bloqueio registrado; não se inventou nem se contornou proteção.

## Indicadores/fatores
- Implementados: preço (momentum/low-vol), macro (Selic nível/vol, P(recessão)).
- Fundamentais (Value/Quality/Growth/Profitability/FinStrength/Investment): pendentes.
- Normalização/pipeline: implementável; execução conforme fatores disponíveis.

## Resumo
| Fonte | Status | Dados reais? | Usado em |
|-------|--------|--------------|----------|
| COTAHIST preços | disponível | sim | CAMP-B (preço) |
| BCB SGS | disponível | sim | CAMP-B (macro) |
| CVM fundamentais | bloqueado/404 | não | motor pronto; CAMP-A/B pendente |
