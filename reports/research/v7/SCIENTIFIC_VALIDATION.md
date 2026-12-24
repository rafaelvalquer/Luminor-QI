# SCIENTIFIC_VALIDATION.md — Validação científica (V7)

> Metodologia (Fase 10) e status das implementações. Nenhum resultado validado
> para homologação nesta execução.

## Implementado (reaproveitado do V6.2)
- Walk-forward/expanding/rolling, validação aninhada (seleção no inner-train,
  teste externo), purged/embargo, block/stationary bootstrap, Monte Carlo (conceito),
  Holm-Bonferroni/BH.
- Composição de retornos **não sobreposta** (correção Fase 0.4).
- Look-ahead adversarial (futuro não altera passado) em motor/indicadores/
  regimes/PIT.

## Pendente / a completar
- CSCV, PBO, PSR, DSR, White Reality Check, Hansen SPA aplicados formalmente à
  família de fatores/estratégias V7 (há implementações/referências no V6.2).
- Inferência por célula (n, IC IR, t) e correção no CAMP-B (próxima iteração).
- Validação de modelos ML/GP (Fase 6) quando executados.

## Regras (Fase 10 item 24)
- Não usar dados de teste para escolher fatores/modelos/parâmetros/pesos/horizontes/
  critérios. Registrar todas as tentativas (viés de seleção).
- Não compor janelas sobrepostas como independentes.
- Reprodutibilidade: seed, versão, commit, hashes, custos, parâmetros.

## Classificação
Sem VALIDADO para homologação; resultados negativos/bloqueios preservados.
