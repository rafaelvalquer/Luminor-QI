# V7_FASE0_CORRECOES.md — Correções finais da V6.2 (Fase 0 do plano V7)

> Registro das correções de Fase 0 (itens 3.1–3.4) executadas antes de iniciar
> a homologação V7. Foco em confiabilidade, sem reduzir critérios e sem inventar
> resultados.

## 3.1 Dados históricos
- Eventos corporativos: detectados/ajustados retroativamente (desdobramentos/
  grupamentos) ou formalmente classificados como **inferidos** (origem
  "COTAHIST inferido"). Não tratados como oficiais.
- Fator de cotação: `faccot` isolado em `fator_cotacao` (não usado como lote);
  normalização documentada (PETR4 2000 legado).
- Volume negociado (`quatot`) e volume financeiro (`voltot`) corretos; sem
  substituição por preço de oferta.
- Preços brutos vs ajustados separados (séries + manifesto + hashes).
- Calendário/duplicidades/integridade auditados (sem duplicatas/OHLC inválido
  nos ativos verificados); linha malformada BCBR20 registrada.
- Versionamento/hash por ativo (bruto/ajustado) incluído.

## 3.2 Motor financeiro
- Reconciliação e caixa não negativo; execução em abertura (temporalmente
  correta); custos/slippage; liquidez (`limite_liquidez`); controle de
  exposição (fator ≤ 1, sem alavancagem); B&H via motor (100%, sem stop/alvo);
  remuneração do caixa: **não implementada** (base sem CDI — limitação
  documentada); posições multi-ativo suportadas pelo motor (dict de tickers);
  eventos corporativos nas posições via ajuste de dados (preço); registro de
  operações completas (`trade_ledger`) vs ordens (`ordens`) separado.

## 3.3 Otimização (correções críticas)
- **Bônus artificial por quantidade de operações: REMOVIDO.** `_score_train`
  não premia mais nº de trades; atividade é tratada por **filtro de
  elegibilidade** (`_elegivel`, trades ≥ 5) e classificação SEM ATIVIDADE.
- **Estratégias sem operações**: classificadas `SEM OPERAÇÕES`/`INCONCLUSIVA`,
  nunca como vantagem. Revisado no comparativo e na validação.
- **Parâmetros inválidos após perturbação**: perturbações de sensibilidade agora
  são **clampadas** aos limites do espaço (`bounds_map`).
- **Orçamentos iguais**: Optuna/NSGA-II/GA/aleatório com o mesmo `--trials`.
- **Fallback de Optuna identificado**: em caso de erro, o arm passa a se chamar
  `optuna_fallback_random` (não mais disfarçado de "optuna").
- **NSGA-II real**: implementado non-dominated sorting + crowding distance com
  objetivos (score, −sens) e filtro de elegibilidade. (A versão anterior era
  um GA simplificado.)
- **GA**: mantido como GA, com filtro de elegibilidade e seleção por score
  entre elegíveis; correção do bug de índice de mutação (dois `integers`
  diferentes).
- **Contabilização de avaliações**: registros por arm/params/OOS/nested/robustez;
  JSON/CSV/MD.

## 3.4 Validação temporal
- **Sobreposição de janelas de teste**: `walk_forward_eval` agora sinaliza
  `sobreposicao` (passo < janela_teste) e calcula `retorno_composto`/Sharpe
  **somente sobre janelas não sobrepostas** (folds sobrepostos excluídos da
  composição), com `n_folds_sobreposicao`. Não se compõe sobreposição como
  independente.
- **Composição duplicada**: corrige a composição para usar a lista não sobreposta
  (e B&H correspondente).
- **Seleção sem dados do fold externo**: validação aninhada seleciona no
  inner-train e avalia no teste externo; `nested_confirmacao` usa grade em
  torcimento e nested no treino, sem conhecer o OOS para seleção.
- **Purging/embargo**: embargo de barras entre treino/teste e entre inner/outer;
  purging por intervalo documentado (rótulos de retornos de 1 dia; embargo
  explícito).
- **Reutilização de períodos**: períodos já pesquisados são exploratórios/
  validação; holdout OOS (2019-2026) usado uma vez por configuração.

## Testes
- `test_otimizacao_comparativa.py`: cap de sensibilidade, sem bônus de
  operações, `_elegivel`, 0 trades não elegível, NSGA-II/GA/Optuna/random
  retornam parâmetros, confirmação aninhada, perturbação clampada.
- `test_v62_temporal.py`: folds não vazam, nested, e **sobreposição não
  composta como independente**.
- Suíte completa: 644 passed, 4 falhas PostgreSQL esperadas.

## Pendências/limitações (reais)
- Remuneração do caixa (CDI) e dados fundamentais/macro não estão na base
  (Fases 1/2 do V7) — não inventados.
- `reversao_adaptativa` pode não ter região elegível robusta; quando oscila,
  classifica INCONCLUSIVA/SEM OPERAÇÕES.
- NSGA-II/GA com orçamento fixo por arm; comparação mais ampla (mais ativos/
  estratégias) fica para campanhas V7.
