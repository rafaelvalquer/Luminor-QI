# LOOKAHEAD_AUDIT.md — Auditoria de look-ahead / data leakage (P0)

Escopo: `camp_fba_bench.py`, `camp_fba_reeval.py`, `camp_fbc_20ativos.py`,
`camp_fba_validacao.py`, `core/benchmark/cash_allocation.py`, `metrics.py`,
`validacao_avancada.py`, `fator_validacao.py`, `v7_fator_walkforward.py` e demais
módulos de pesquisa/backtest/OT/ML/GP/portfólio.

Achados e correções (V7.2):

## 3. Look-ahead no sinal vs retorno do mesmo dia (CORRIGIDO)
- **Bug**: `mom = P.pct_change(n); sinal = mom>0; retorno = sinal*rets` usava o
  fechamento de T para capturar o retorno de T. Presente em camp_fba_reeval,
  camp_fbc, camp_fba_validacao (e em simuladores vetorizados antigos).
- **Correção**: motor `core/benchmark/execucao.py::backtest_causal` aplica
  `posicao_execucao(sinal, lag=1)` (sinal T -> execução T+1) e contabiliza só
  retornos pós-execução. Campanhas reescritas em 3 cenários (A antigo/look-ahead
  marcado INVÁLIDO; B causal-sem-custo-caixa; C integral).
- **Teste**: `test_lag_evita_retorno_do_mesmo_dia`, `test_futuro_nao_altera_passado`,
  `test_posicao_execucao_shift`.

## 7. Dupla aplicação da exposição (CORRIGIDO)
- **Bug**: `_backtest` retornava `ret` já escalado por posição e depois
  `_equity_com_caixa` fazia `e*r + (1-e)*r_cx`, aplicando `e` duas vezes.
  Idem em `cash_allocation` onde `pos` (0/1 por ativo) era somado e clipado a 1
  enquanto `num` somava retornos (dobrando).
- **Correção**: `backtest_causal` usa `w = pos*pesos`, `expo=w.sum()` e
  `num=(w*rets).sum()`; retorno do capital = `num + (1-expo)*r_cx` — **exposição
  uma única vez**. `cash_allocation` mantém a formulação por slice com `w`/`expo`
  consistentes (verificado: 100% long ≡ buy&hold; 50% ≡ 0.5*média).
- **Teste**: `test_exposicao_aplicada_uma_vez`, `test_backtest_causal_exposicao_parcial_sem_dobra`.

## 9. alfa/beta com retorno transformado duas vezes (CORRIGIDO)
- **Bug**: em `camp_fba_reeval`, `mkt = rets.mean(axis=1)` (já retornos) e depois
  `mkt.pct_change()` — dupla transformação.
- **Correção**: usar `mkt` (retornos) direto em `alfa_beta`/`medir_tudo`; só a
  equity vira retorno via `pct_change`. Testes `test_alfa_beta_sintetico_conhecido`,
  `test_alfa_beta_nao_aplicar_pct_change_duplo`.

## 4. Preenchimentos não causais (CORRIGIDO)
- **Bug**: `bfill()`/`backfill` em `taxa_caixa` (reeval/fbc) e em
  `cash_allocation` preencheva início com valores futuros.
- **Correção**: usar `ffill` apenas; início sem taxa = 0 (sem remuneração
  retroativa). Teste `test_sem_bfill_inicio_zero`, `test_sem_bfill...`.

## Outras categorias auditadas (estado)
- **Survivorship**: o painel usa tickers fixos da B3 (não amostra de sobreviventes
  otimista), mas tickers/histórico podem ter inclusões/exclusões — documentado.
- **Selection/overfitting**: DSR/CSCV/PBO implementados corrigidos (P4); ver
  `STATISTICAL_VALIDATION.md`.
- **Execução impossível**: `backtest_causal` não executa no mesmo dia do sinal;
  slippage/custo parametrizados; sem alavancagem/short implícito (sinal 0/1 ou
  fracao não negativa na FBB).
- **Erros contábeis/dupla contabilização de proventos**: `buyhold` e CAISO
  reconciliam; proventos contados uma vez (testado em V7.1).
- **Unidades**: SGS 432 em % (convertido p/ fração); CDI diário por
  `(1+t)^(1/dias_ano)`; testes `test_cdi_nao_trat_anual_como_diario`.

## Pendências / limitações
- Eventos corporativos reais ainda indisponíveis (bloqueio P3) → séries de preço
  brutas; a correção causal NÃO corrige ausência de ajuste/proventos.
- Ibovespa/CDI diário não confiáveis (SGS) → benchmarks parciais.
- Módulos não auditados linha-a-linha (ML/GP/otimização/portfólio) devem passar
  pela mesma checklist; testes adversariais são o vetor de cobertura.
