# HYPOTHESIS_REGISTRY.md — Registro de hipóteses V7

> Cada hipótese falsificável. Status: IMPLEMENTADO/TESTADO/VALIDADO/HOMOLOGADA.
> Sem homologações. Fundamentais: PENDENTE (CVM bloqueado).

| ID | Hipótese | Fonte info | Estado | Teste | Resultado | Classificação |
|----|----------|-----------|--------|-------|-----------|---------------|
| H7-01 | Momentum de preço (20/126d) tem IC positivo vs retorno futuro | preços (COTAHIST) | implementado | Inferência (IC/t/Holm/2-saes) + OOS rigoroso (NW/BB/não sobreposto) | momentum_126 in-sample sig. (H20/H60) MAS instável 2-saes; OOS rigoroso: t_HAC 0,34–0,80, BB inclui 0, ~50% obs positivos → **não robusto OOS**. momentum_20 marginal | EXPLORATÓRIA / DESCARTADA OOS |
| H7-02 | Low-vol (vol 20/60d) tem IC positivo / protege | preços | implementado | Inferência | IC negativo significativo (t −3 a −8, Holm 0) → short leg | DESCARTADA |
| H7-03 | Regime/macro (Selic/CDI nível) tem IC / altera retornos | BCB SGS | implementado | Inferência temporal | IC +0,009, t=0,4 (não sig.); interação macro×momentum_20 agora tem T>0 (fix de alinhamento): H5 DESCRITADA (t −2,9), H60 EXPLORATÓRIA (t=2,4 instável) | EXPLORATÓRIA |
| H7-14 | Interação low_vol_20 × vol_60 tem IC positivo e estável (validado rigoroso OOS) | preços | implementado | Walk-forward purgado + Newey-West + bootstrap blocos + IC não sobreposto | In-sample PROMISSORA (H20/H60). OOS rigoroso: H20 IC_no +0,0449 t_HAC 1,97 BB [0,0089,0,0899] exclui 0, mas frac+ 0,56 (<0,60) → não confirmado; H5/H60 não significativos. Veredito: sugestivo, não confirmado, não homologável | DESCRITIVA/EXPLORATÓRIA (sugerida) |
| H7-04 | Value (P/L, EV/EBIT) tem IC positivo | fundamentais CVM | BLOQUEADO | — | — | pendente |
| H7-05 | Quality (ROE/ROA/ROIC) tem IC | fundamentais | BLOQUEADO | — | — | pendente |
| H7-06 | Growth (cresc. receita/lucro) tem IC | fundamentais | BLOQUEADO | — | — | pendente |
| H7-07 | Financial strength (dívida/EBITDA, liquidez) tem IC / reduz risco | fundamentais | BLOQUEADO | — | — | pendente |
| H7-08 | Value+Quality interação (ablação) | fundamentais | BLOQUEADO | — | — | pendente |
| H7-09 | Momentum fundamentalista (acel. lucro/margem) | fundamentais | BLOQUEADO | — | — | pendente |
| H7-10 | Reação a resultados (PEAD) após divulgação | fundamentais+eventos | BLOQUEADO | — | — | pendente |
| H7-11 | Rotação setorial por regime macro | macro+setor | parcial | — | — | pendente |
| H7-12 | Retornos residuais (PCA/fatorial) previsíveis | preços (e fundamentais) | implementável | — | — | pendente |
| H7-13 | Probabilidade condicional multifatorial | multi | modelo pendente | — | — | pendente |

Regras: hipótese falsificável; não assumir resposta positiva; sem homologação sem
evidência integral; fundamentalis pendentes de coleta legítima CVM.
