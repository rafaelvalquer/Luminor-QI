# V7_SCIENTIFIC_CATALOG.md — Catálogo de fatores, indicadores e métodos (V7)

> Status: IMPLEMENTADO / TESTADO / VALIDADO / HOMOLOGADO (separados). Nada é
> homologado nesta execução.

## Fatores (Fase 3)
| Fator | Indicadores | Status dados | Status impl. |
|-------|-----------|-------------|-------------|
| VALUE | P/L, P/VP, EV/EBIT, EV/EBITDA, Earnings Yield, FCF Yield, Div Yield, val. setor/hist | PENDENTE (CVM) | modelo de indicadores (fase 1) |
| QUALITY | ROIC, ROE, ROA, margens, estabilidade, conversão lpg→caixa, endividamento | PENDENTE | idem |
| GROWTH | cresc. receita/lucro/EBITDA/FCF, aceleração, margens | PENDENTE | idem |
| MOMENTUM | momentum preço (20/60/126), fundamental, força relativa, ajustado vol | PREÇO real | implementado (CAMP-B) |
| LOW_VOL | vol histórica, beta, downside vol, drawdown, ES, estabilidade | PREÇO real | implementado (CAMP-B) |
| PROFITABILITY | rent. operacional/soc/ativo, lucro bruto/ativo, FCF/ativo | PENDENTE | modelo |
| FINANCIAL_STRENGTH | solvência, liquidez, dívida, cobertura, FCF, deterioração | PENDENTE | modelo (setor-aware) |
| SIZE | mkt cap, liquidez, tamanho | PREÇO/liquidez parcial | implementado |
| INVESTMENT | cresc. ativos, CAPEX, eficiência, retorno incremental | PENDENTE | modelo |

## Normalização (Fase 3 item 10)
Rank/percentil, z robusto (MAD), winsorização controlada, normalização setorial/
histórica, neutralização tamanho/setor, tratamento de ausentes — implementável
sobre fatores calculados; registra original vs transformado; só dados disponíveis.

## Métodos de descoberta (Fase 4)
IC/RankIC, ICIR, estabilidade, decils, monotonicidade, correlação/MI, valor
incremental, horizontes 5/10/20/60/126/252, p-valores corrigidos (Holm/FRD).
Implementado: IC (Spearman) e agregação; inferência formal (n por célula) pendente.

## Estratégias V7 (Fase 5) — mapa
V7-EXP-01 Value, -02 Quality, -03 GARP, -04 Q+V, -05 V+M, -06 momentum
fundamentalista, -07 deterioração, -08 PEAD/reação a resultados, -09 rotação
setorial, -10 força relativa fundamental, -11 retornos residuais (PCA/fatorial),
-12 arb. multifatorial (multiativo), -13 defensiva, -14 probabilidade condicional,
-15 adaptativa, -16 ML, -17 GP, -18 portfólio.
Status: dependem de fundamentais (pendente) e/ou infraestrutura de portfólio/
multiativo; a implementação é progressiva após CAMP-B/CAMP-A.

## ML / evolução (Fase 6)
Modelos (ridge/lasso/elasticnet, RF/ET/GBM/HGB, etc.), alvos (absoluto/excedente/
ranking/probabilidade/drawdown/deterioração), GP/regressão simbólica com penalização,
NSGA-II/Optuna/DE/CMA-ES, pesos multifatoriais. Implementado: GP (existente),
Optuna/NSGA-II/GA (comparativo V6.2); ML V7 e regulação de pesos: pendente.

## Adaptativo / Portfólio (Fases 7-8)
MoE/BMA/ensemble/stacking/bandits; carteiras (EW/MV/ERC/HRP/Markowitz/BL/CVaR/
robust/vol-targeting) e rebalanceamento. Implementado: seleção adaptativa simples
(V6.2), portfólio igual-peso (V6.1); carteiras avançadas e capital compartilhado
V7: pendente (infraestrutura).

## Validação (Fase 10)
Walk-forward/expanding/rolling/nested/purged/embargo/block-stationary bootstrap/MC/
CSCV/PBO/PSR/DSR/WRC/Hansen SPA/Holm/FRD. Implementado: WF/nested/purged/embargo/
Holm/BH/bootstrap (V6.2); PBO/PSR/DSR/CSCV: a confirmar/implementar conforme.

## Classificação (Fase 14)
INVÁLIDA / SEM ATIVIDADE / INCONCLUSIVA / DESCARTADA / EXPLORATÓRIA / PROMISSORA /
HOMOLOGADA / DETERIORADA. Nenhuma HOMOLOGADA.
