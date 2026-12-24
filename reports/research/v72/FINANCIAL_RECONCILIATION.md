# FINANCIAL_RECONCILIATION.md — Reconciliação patrimonial obrigatória (P1/6)

Regra: para cada instante, **Patrimônio = caixa + valor de mercado das posições +
direitos financeiros − obrigações**, com registros de ordens/execuções/quantidades/
preços/custos/slippage/posições/caixa/capital reservado/liquidação/proventos/
remuneração de caixa/patrimônio consolidado. Qualquer divergência invalida o
experimento.

## Implementação e verificação

- `core/benchmark/execucao.py::backtest_causal` retorna `patrimonio`, `equity`,
  `caixa`, `exposicao`, `custos` e `reconciliado` (verifica
  `patrimonio == equity + caixa` a cada data). Testes:
  `test_backtest_causal_reconciliado_com_custos`, `test_reconciliacao_e_caixa_so_na_parcela_fora`.
- `core/benchmark/buyhold.py::simular_buyhold` reconciliar (`reconciliado`) e evita
  dupla contabilização de proventos (caixa OU reinvestimento, nunca ambos).
- `core/benchmark/cash_allocation.py` reporta `valor_equity + caixa == patrimonio`
  (testado) e não remunera caixa em dobro (testado).
- Custos descontados no patrimônio (não criam capital): teste com/sem custo mostra
  patrimônio com custo < sem custo.

## Regras contábeis aplicadas
- Quantidade/custo médio: modelado por posições/caixa no simulador de alocação e
  buy&hold (proventos por ação, reinvestimento ao preço do ex-date).
- Proventos/JCP: crédito único (caixa ou reinvestimento); série de retorno total
  do pipeline de CA não inclui provento e o total-return adiciona uma vez.
- Caixa remunerado: só na parcela não investida `(1-exposicao)`, à taxa configurável
  (Meta Selic proxy / CDI quando válido), composição diária; nunca em dobro.
- Sem saldo negativo não autorizado: exposição clipada em [0,1]; sem alavancagem
  nos simuladores de triagem.

## Reconciliação automática / gate
- `reconciliado` é resultado explícito; divergência -> aviso "DIVERGENCIA DE
  RECONCILIAÇÃO" e (no gate P5) invalida o experimento.
- Gate científico (`core/research/gate_cientifico.py` a criar/integrar) deve exigir
  `reconciliado == True`, causalidade (lag), custos aplicados, benchmarks e
  validação antes de qualquer classificação acima de EXPLORATÓRIO.

## Pendências
- MotorExecucao oficial (orders/execuções/estado completo) é alvo de P1; este módulo
  é triage vetorizado causal, classificado como exploratório e a ser comparado ao
  motor oficial. Proventos reais/eventos corporativos bloqueados (P3).
