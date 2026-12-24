# V7_STATUS.md — Status da V7

> Data: 2026-12-24. Legenda: IMPLEMENTADO ≠ TESTADO ≠ VALIDADO ≠ HOMOLOGADO.
> Nenhuma estratégia homologada. Resultados negativos/bloqueios registrados.

## Fase 0 — Consolidação V6.2: CONCLUÍDA
- Correções 3.1–3.4 em `reports/research/v62/V7_FASE0_CORRECOES.md` e
  `RELATORIO_CONSOLIDADO_V62.md`. Suíte 644 passed / 4 PostgreSQL esperadas.

## Fase 1 — Fundamental Data Engine: PARCIAL (motor ok; coleta bloqueada)
- IMPLEMENTADO: schema (`core/fundamental/models.py`), PIT engine
  (`core/fundamental/pit_store.py`, reusa `PointInTimeManager` STRICT), indicadores
  setor-aware (`SETOR_INDICADORES`), testes adversariais (`test_fundamental_pit.py`).
- BLOQUEIO: coleta CVM — endpoints consultados retornaram 404/não confirmados;
  sem dados reais. Não inventados. Próximo: validar endpoint/licença e coletar.
- CAMP-A (integridade): não executado (sem dados reais).

## Fase 2 — Macro Engine: IMPLEMENTADO (dados reais acessíveis)
- IMPLEMENTADO: cliente BCB SGS (`core/macro/client.py`, com Accept header; cache),
  regimes causais (`core/macro/regimes.py`, HMM expansível), limitação de vintages.
- TESTADO: fetch SGS 11/432 funciona. VALIDADO (PIT estrito): N/A — SGS sem
  vintages; registrado como limitação (`limiacao_vintages`).

## Fase 3/4 — Fatores e Factor Discovery: PARCIAL (CAMP-B)
- Fatores de PREÇO (momentum, low-vol) e MACRO (Selic nível/vol, P(recessão))
  com dados reais (COTAHIST + BCB). Fundamentais: PENDENTE (CVM bloqueado).
- CAMP-B em execução → `reports/research/v7/FACTOR_RANKING.{md,csv,json}`.
- Inferência formal (n por célula, correção Holm aplicada) pendente nesta versão.

## Fases 5-11
- Dependem de fundamentais (Fase 1) e/ou infraestrutura (portfólio/multiativo/ML V7).
- Início condicional após validação de dados/fatores (campanhas progressivas).

## Classificações (até agora)
- Estratégias: nenhuma PROMISSORA/HOMOLOGADA em V7. Fatores: a definir por CAMP-B
  (exploratórios/descartados; sem homologação).

## Próximos passos
1. Validar endpoint/licença CVM e coletar fundamentais (se permitido) → CAMP-A/B.
2. Completar inferência formal (n/correção) e interações/ablação.
3. Integrar fatores promissores ao MotorExecucao (quando houver evidência).
4. Macro: regimes/avaliação; ML/GP/portfólio conforme Fases 5-8.
