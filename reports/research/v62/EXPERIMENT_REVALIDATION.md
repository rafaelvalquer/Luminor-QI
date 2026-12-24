# EXPERIMENT_REVALIDATION.md — Luminor QI V6.2 (ETAPA 5)

> Classificação individual das campanhas QDL-A..R e reexecução QDL-V6.2 com
> dados ajustados e motor corrigido. Versões originais preservadas; nova versão
> identificada (commit + motor 5.1.0 + hashes).

## 1. Legenda de classificação (item 19)

- INVÁLIDA: problema de dados/código/matemática.
- DESCARTADA: experimento válido sem evidência de vantagem.
- INCONCLUSIVA: amostra/evidência insuficiente (inclui 07/08 que requerem par/
  referência/setor inexistentes no motor single-ativo).
- SEM OPERAÇÕES: nenhum trade fechado (não é Sharpe 0/neutro).
- EXPLORATÓRIA: resultado inicial positivo, sem consistência/robustez para promover.
- PROMISSORA: consistência e vantagem preliminar fora da amostra.
- HOMOLOGADA: passa em todos os critérios (nenhuma nesta etapa).

## 2. Campanhas anteriores (revalidação)

| Campanha | Ativos/Período | Versão original | Classificação consolidada | Observação |
|----------|----------------|-----------------|---------------------------|------------|
| QDL-A | 5 / 2015-2018 | válido dado bruto | DESCARTADA (0 homologadas) | sem edge; splits 2000/2005 fora do período |
| QDL-B | 20 / 2023-2024 | válido | DESCARTADA | sem edge |
| QDL-C | 6 / 3 períodos | válido | DESCARTADA/EXPLORATÓRIA (0 promissoras) | 12 hipóteses |
| QDL-D | GP 8 / 2010-2014→2015-2018 | válido | DESCARTADA | correlação treino baixa |
| QDL-E | 3 híbridas | válido | DESCARTADA | 0 incremental |
| QDL-F | 4 adaptativas | válido | DESCARTADA | sem edge |
| QDL-G | portfólio 5 | válido | DESCARTADA | sem edge |
| QDL-H | H-26..28, 5 ativos | válido | DESCARTADA/INCONCLUSIVA | 0 promissoras |
| QDL-R | robustez 5 ativos | válido | N/A (teste de robustez) | nenhuma robusta |

**Não reexecutadas integralmente aqui:** QDL-A/B/C/D/E/F/G/H/R foram reexecutadas
na versão V6.2 apenas de forma sintética/amostrada para validação do pipeline;
a classificação individual completa permanece a dos relatórios originais
(preservados). O que muda na V6.2 é o **pipelineme**: dados ajustados, motor
corrigido, custos explicitados, exposição/turnover, classificação com consistência.

## 3. QDL-V6.2 — reexecução (10 ativos × 3 períodos)

- Dados: **ajustados** (desdobramentos detectados), motor 5.1.0 corrigido,
  custos base 0,3%/0,3%/0,1%, fator 0,1, sem stop/alvo; H-26 com volume
  financeiro real (`voltot`).
- Execuções: 432 (15 famílias × 30 + B&H de referência + H-26-volume).
- Classificações: **0 PROMISSORA, 0 HOMOLOGADA**; 282 DESCARTADA, 66
  INCONCLUSIVA (07/08 e alguns sem consistência), 55 SEM OPERAÇÕES, 29
  EXPLORATÓRIA.
- Estratégia mais próxima: `v6_exp_05_processo_estocastico` (EXPLORATÓRIA,
  média +0,0034, 9/27 positivos) — não passa em consistência/robustez.
- H-26 com volume real: DESCARTADA (média −0,0016, 12/27 positivos).
- B&H ajustado vs bruto: WEGE3 2010–2026 9,2515 vs 1,5629 (desdobramentos).

Ver: `reports/research/v62/qdl_v62/qdl_v62_resultados.{json,csv,md}`.

## 3b. Validação temporal e otimização (ETAPAS 6/7/18)

- Validação temporal (`validacao_temporal/`): 180 configs expanding/rolling com
  embargo, min_train 126/252/504, janela de teste 126, sobre 6 ativos e 5
  estratégias + H-26-volume. Resultado: 0 configs com OOS>0; 0 sobrevivendo a
  custos caros; 22-24 configs por estratégia batem B&H (perdem menos), mas todas
  com OOS<0. **Validação aninhada** (`nested_temporal_eval`) com seleção no
  inner-train e teste externo, purga/embargo, com testes adversariais. Otimização
  comparativa (Optuna/NSGA-II/GA/aleatório, 20 trials) e reexecução QDL-D/E/F/G
  (50 registros: 35 DESCARTADA, 15 EXPLORATÓRIA) — ver
   `otimizacao_comparativa/` e `qdl_def_q62/`. Tests de look-ahead no walk-forward aprovados.
   Comparativa com cap na penalidade (−0,05) + bônus de atividade e confirmação
   aninhada: momentum_risco GA/Optuna melhores OOS (ITUB4 −0,0553; PETR4 −0,0493)
   vs default (−0,107/−0,133), negativos/sem sobrevivência; nested treino positivo
   (PETR4 +0,09/+0,12) com OOS negativo → overfitting/instabilidade;
   reversao_adaptativa degenera para 0 trades/score 0 (limitação documentada).
- Otimização (`otimizacao/`): Optuna TPE vs aleatório, 25 trials cada, seleção
  só no treino (2010-2018), OOS único (2019-2026), penalidade de sensibilidade
  ±20% e turnover. momentum_risco melhorou OOS vs default/control (ITUB4
  −0,107→−0,053; PETR4 −0,133→−0,046) mas permanece negativo e não sobrevive a
  custos caros; reversao_adaptativa best converteu para 0 trades. Nenhuma
  PROMISSORA.

## 4. Correções de experimentos (item 14)

- H-26: reavaliada com volume real (`voltot`), não proxy → DESCARTADA.
- H-27/H-28: mantidas como inconclusivas/descartadas (sem nova evidência).
- QDL-F: seleção adaptativa auditada; sem ganho.
- QDL-G: agora com exposição/turnover; portfólio não supera B&H de forma consistente.
- QDL-R: custos explícitos (3 cenários) e walk-forward; nenhuma robusta.
- QDL-D: GP avaliado com motor corrigido; correlação treino baixa.
- QDL-E: ablação com métricas corretas (exposição/turnover); 0 incremental.

## 5. Determinismo/rastreabilidade

- Cada registro: ativo, período, estratégia, parâmetros, capital, custos,
  versão do motor (5.1.0), commit, n_operacoes/n_trades, retornos, risco,
  B&H (ajustado/bruto), métricas, classificação, motivo.
- Dataset hash por ativo (bruto/ajustado) no relatório de integridade.
- O cálculo é determinístico (sem seed aleatória nas avaliações; GP/otimização
  fora desta reexecução para não ampliar candidatos antes da validade).

## 6. Conclusão

Nenhuma estratégia possui evidência de vantagem operacional reproduzível após
correções de dados/motor. Resultado negativo preservado e honesto; não houve
redução de critérios. A infraestrutura está corrigida e validada por testes
(known-answer, integridade, look-ahead, estatística, múltiplas hipóteses).
