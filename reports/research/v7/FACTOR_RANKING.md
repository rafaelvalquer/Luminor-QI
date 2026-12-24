# V7-CAMP-B — Fatores individuais (descoberta preditiva)

Gerado em: 2026-12-24T12:10:15.007419

## Ranking por fator (IC mediano de Spearman vs retorno futuro)

| Fator | Origem | n IC | IC médio | Mediana | Min | Max | Classificação |
|-------|--------|------|----------|---------|-----|-----|---------------|
| macro_selic_nivel | macro | 1 | +0.0125 | +0.0125 | +0.0125 | +0.0125 | EXPLORATÓRIA |
| preco:low_vol_20 | preco | 60 | -0.0154 | -0.0040 | -0.2258 | +0.0955 | DESCARTADA |
| preco:momentum_20 | preco | 60 | -0.0305 | -0.0255 | -0.2115 | +0.1522 | DESCARTADA |
| preco:vol_60 | preco | 60 | -0.0389 | -0.0118 | -0.2813 | +0.0718 | DESCARTADA |
| preco:momentum_126 | preco | 60 | -0.0427 | -0.0515 | -0.2255 | +0.2168 | DESCARTADA |

## Fundamentais

- Status: PENDENTE_BLOQUEIO. Endpoints CVM consultados retornaram 404/não confirmados; sem dados fundamentais reais nesta execução. Motor e schema implementados (core/fundamental) e prontos para coleta legítima.
- Motor fundamentalista (schema + PIT + indicadores setor-aware) implementado em `core/fundamental`.

## Limitações

- SGS sem vintages: série é a mais recente por data de referência; ressalva para PIT estrito.
- IC por fator/ativo/horizonte sem n registrado por célula nesta versão; correção de múltiplas hipóteses e inferência formal são pendentes (próxima iteração).
- Não há homologações; fatores são exploratórios/no máximo descartados.
