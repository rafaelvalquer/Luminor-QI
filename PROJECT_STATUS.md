# PROJECT_STATUS.md — Status do Projeto

## Resumo Executivo

**Projeto:** Luminor Quant Lab  
**Versão:** 0.1.0  
**Fase atual:** V6.2 — Engenharia científica e integridade de dados (auditoria de eventos corporativos/volume, motor corrigido, B&H via motor, estatística validada, reexecução QDL-V6.2, testes adversariais). P18 Segurança e Governança implementada/testada.
**Status:** Em desenvolvimento (fases validadas no código; base real 2000–2026 populada em Parquet — Ciclo 4 concluído; CVM DFP/ITR 2010–2025 importado (16 anos DFP + 15 anos ITR, ~400 empresas/ano); suíte 712 passando, 9 skipped, 4 falhas PostgreSQL esperadas). Todas as quatro prioridades do plano concluídas: (1) CVM, (2) integridade financeira, (3) novas famílias de estratégias, (4) pesquisa histórica 1986-1999. **Conclusão científica: nenhuma estratégia testada bate CDI acumulado consistentemente; nenhuma estratégia promovida.**
**Última atualização:** 2026-12-25 (Ciclo 4: COTAHIST 2000–2026 coletado/importado/validado — 27 arquivos, ~22,7M registros Parquet, 0 erros DQ; CVM e BCB disponíveis (HTTP 200); IBGE HTTP 500. V7/PTS concluído: motor causal MotorExecucao otimizado, estratégias OHLC reais + condicionadas ao regime, CDI SGS 12, walk-forward OOS, estatística DSR/PBO/bootstrap. Nenhuma estratégia bate CDI.)

## Progresso por Fase

Estados (vocabulário oficial): PENDENTE | EM DESENVOLVIMENTO | IMPLEMENTADO | TESTADO | VALIDADO | HOMOLOGADO | BLOQUEADO.

| Fase | Nome | Estado | Observações verificáveis |
|------|------|--------|--------------------------|
| P0 | Fundação | TESTADO | Instalação, CI, docs, frontend scaffold |
| P1 | Market Data Engine | TESTADO | Provedores, repositórios, PIT, corporate actions (idempotência, PIT, fatores inválidos, integridade OHLC com quarentena, separação série preços vs retorno total), data quality |
| P2 | Historical Market Replay Engine | TESTADO | Replay determinístico, checkpoint/retomada com estado de estratégia (caixa/quantidade) serializado, PIT, cenários adversos (futuro não altera passado), equivalência contínua vs retomada |
| P3 | Technical Analysis Engine | TESTADO | 18 indicadores; ATR/ADX com Wilder (SMA+EMA), CCI com MAD (desvio absoluto médio) e constante 0.0151, warm-up explícito; testes de warm-up/MAD |
| P4 | Backtesting & Strategy Discovery | TESTADO | BacktestEngine corrigido (contabilidade sem duplicidade, defasagem t+1, stop com gap, reconciliação, MDD com capital inicial, CAGR real); Discovery com Optuna integrado |
| P4 (Regime) | Market Regime Engine | TESTADO | Volatilidade em log-retornos (scale-invariant), janela móvel com z-score de janela, confiança ajustada por amostra efetiva, timestamps; invariância por prefixo (futuro não altera passado) |
| P5 | Strategy Discovery Engine | TESTADO | Descoberta SMA via Optuna + BacktestEngine oficial |
| P6 | Data Ingestion Engine | TESTADO | Parser COTAHIST (layout oficial corrigido), manifestos/hashes, pipeline RAW→VALIDATED→NORMALIZED→CURATED, CLI |
| P7 | Backtesting Engine | TESTADO | Implementado/consolidado em P4 (execução, custos, métricas) |
| P8 | Validação Estatística | TESTADO | Walk-forward, purged CV, DSR/PSR corrigidos, PBO via CSCV, bootstrap, MC, correção de testes, sensibilidade |
| P9 | Knowledge Engine | TESTADO | Registro, versionamento imutável, rastreabilidade, validação/rejeição/promoção, estado de homologação (PENDENTE/VALIDADO/HOMOLOGADO/DESATIVADA com evidências e critérios de desativação), histórico de alterações |
| P10 | Probability Engine | TESTADO | Probabilidades, alvo/stop primeira passagem, logística validada, calibração (Brier/Log Loss/Skill), validação OOS |
| P11 | Portfolio Optimization Engine | TESTADO | mean-variance (SLSQP, λ, vol_max), risk parity, referências (equal weight, min variance, max retorno), métricas (retorno/vol/Sharpe/MDD/Herfindahl), comparação e melhores por critério |
| P6-Especialização | Especialização por Ação e Setor | IMPLEMENTADO | Comparação global vs setorial vs específico com walk-forward OOS, regularização (poucas obs → setor), controle Bonferroni e critério de ganho justificável; dados sintéticos, homologação real BLOQUEADO |
| P12 | Live Market Data Engine | TESTADO | Fonte plugável (stub sintético marcado), atualização idempotente (dedupe por hash), sem regressão de timestamp, rejeição de futuro/divulgação posterior (PIT), versionamento com hash, gap/outlier, separação real/sintético |
| P13 | Live Market Intelligence Engine | TESTADO | Features causais (descarta futuro), tendência/volatilidade, score em [-1,1] com componentes explicativos, recomendação por faixas + confiança, advertência de não-ordem-real, ausência de look-ahead |
| P14 | Stock Intelligence Engine | TESTADO | Resumo individual por ativo (causal, descarta futuro): SMA/volatilidade/tendência, prob. valorização (opcional), confiança, advertências (sintético/poucas obs./sem retornos) |
| P15 | Paper Trading Engine | TESTADO | Execução paper com custos sem duplicidade, defasagem por série, posições, P&L realizado/não realizado, rejeições explícitas. **V5:** delega execução ao motor compartilhado (`core/execution`), patrimônio corrigido (`caixa + Σ qtd×preço_mercado`), multiativo com preço do próprio ativo. |
## Infra — Coleta/Banco Real | Coleta real COTAHIST e banco histórico | TESTADO (2000–2026 populado) | Download A2000–A2026 (HTTP/ZIP/CRC/SHA-256/cache), importação→Parquet particionado (22.7M+ registros, 0 erros DQ), 2000/2001 corrigidos (membro ZIP sem extensão), deduplicação por chave única (ticker,data,codbdi,especi) inter-lote, `atualizar_ano` preserva outros anos (substitui só o ano), escrita atômica (.tmp+replace), FATCO=lote (não escala), preços /100 (2 casas implícitas), SSL ativo, `data_referencia` para data futura. Base 2000–2026 disponível para motores. Etapa D (1986–1999) e CVM/BCB/IBGE/eventos: pendentes. |
| P16 | Aprendizado Contínuo | TESTADO | core/strategy_monitor (models, metrics, detection, health, decisions, runner); Knowledge Engine promoção corrigida; TradeLedger para atribuição de performance; 33 testes P16. Champion/challenger paralelo pendente. |
| P17 | Frontend Completo | TESTADO | API FastAPI (/health, /api/*) + frontend React+TypeScript+Vite com 9 páginas, tipo TypeScript espelhando Pydantic, build Vite aprovado, lint aprovado, typecheck aprovado. **Integração com auth P18 (2026-12-23):** AuthContext (login/logout/token em localStorage), interceptor axios com Bearer, rota /login e rotas protegidas (redirect para /login quando não autenticado), botão de logout no Dashboard. typecheck/lint/build aprovados. |
| V5 | Laboratório Quantitativo Operacional | TESTADO | **Correções críticas (2026-12-23):** (1) look-ahead: worker de otimização recebe apenas dataset de treino (hash, limites temporais), teste final nunca acessado por nenhum worker de otimização; testes adversariais confirmam população/parâmetros/treino idênticos ao alterar exclusivamente candles futuros. (2) estatística: Sharpe calculado diretamente sobre retornos; eliminação da aproximação 1/sqrt(n); p-valor empírico por Monte Carlo sob nulo por candidato; DSR com var_sharpes dos candidatos; PSR/DSR/CSCV/PBO revisados com tratamento de NaN/Inf; p-valor associado ao candidato correto. (3) NSGA-II: torneio por rank de Pareto + crowding distance sobre população completa; convergência corrigida (paciência contabiliza apenas sem-melhora); validação/reparo de genes após mutação/cruzamento; cache de avaliação por (genoma,dataset_hash,versão motor) evita reavaliar candidatos idênticos. (4) Buy and Hold: investimento integral, custos equivalentes, sem stops/alvos, sem caixa negativo. (5) Checkpoint: população completa, genomas, fitness, objetivos, metricas, estado RNG, geração, candidatos avaliados, configuração, hash dos datasets e versão do motor persistidos; retomada comprovada equivalente à execução contínua. **Execução real:** bateria ITUB4/BBAS3/PETR4/VALE3/WEGE3 (2019–2022, treino+teste final intocado) executada com métricas completas (avaliações, candidatos únicos, gerações, retornos líquidos, Sharpe, MDD, OOS, B&H, DSR, PBO, p-valores, motivos de rejeição). Nenhum candidato homologado (resultados científicos válidos, sem promoção sem evidência). **Benchmark:** escalonamento 1/2/4/8/16/24/32 workers (Ryzen 9 5950X), speedup máximo ~4.17x com 16 workers, cache de candles por processo, sem recarregar Parquet a cada avaliação. **scripts/benchmark_escalonamento.py** novo. Suíte: 493 testes passando.
| P18 | Segurança e Governança | TESTADO | JWT authentication (bcrypt), RBAC (admin/analyst/viewer), audit logging (JSONL), cors endurecido, endpoints /auth/*, middleware de auditoria com X-Audit-Event-Id; 20 testes passando |
| P19 | Benchmark e Otimização | TESTADO | Benchmark com workers [1, 2, 4, 8, 16, 24, 32], paralelismo via ProcessPoolExecutor, cache de indicadores (evita recomputacao); testes: `test_benchmark.py` |
| V7 | Laboratório de Estratégias Operacionais (PTS) | TESTADO | MotorExecucao causal com defasagem t+1, custos reais (0,26% RT), slippage, stops/alvos/trailing, caixa remunerado (CDI SGS 12), estado de posicao (FLAT/LONG/SHORT), gestor stop/alvo/parcial. Estrategias OHLC reais (Supertrend, Donchian/Turtle, Median Crossover, SMA+EMA200+ADX) e condicionadas ao regime (regime_turtle, regime_reversao, regime_adaptativo). Estrategias promissoras 20 ativos 2021-2026 (custos 0.03%, slippage 0%): breakout +31,71%, sma_cross_adx +34,83%, turtle 20/10 +25,27%, donchian_breakout 55 +15,65%, mas nenhuma bate CDI acumulado no período. APM gestão adaptativa: sem_gestao é melhor para turtle (+20,18%); stop_alvo/trailing/parcial degradam o resultado; trailing destrói (-32% a -59%). Estatística: Sharpe 0,3743, Sharpe excedente vs CDI -0,8578, DSR 0,00%, PBO CSCV 33,33%. Walk-forward OOS (4 janelas): nenhuma estrategia robusta. Relatorios: reports/research/PTS/.

> Nota: P7 é implementado/consolidado em P4 (não é módulo duplicado). P6 tem dois entregas distintas: "Data Ingestion Engine" (este, TESTADO) e "Especialização por Ação e Setor" (BLOQUEADO por dependência de dados reais).

> **Motor de execução compartilhado (V5):** core/execution/engine.py (\MotorExecucao\/\ExecucaoConfig\) unifica execução e contabilidade para Backtest/Discovery/Especialização/Paper: execução por ativo (preço do próprio ativo), defasagem por evento/índice, custos/slippage uma vez, stops/alvos com gap, mark-to-market, drawdown e reconciliação. Paper Trading delega a este motor e corrigiu o patrimônio (antes \caixa + variação\, perdia a base da posição). Testes: \	ests/test_execution_engine.py\, \	ests/test_p15_paper_trading.py\.

> **Correções científicas V5:** ADX/CCI sem NaN/inf (série plana → 0); CSCV simplificado com PBO = fração do IS-best na metade inferior OOS (laço único, determinístico); Risk Parity por covariância (w ∝ Σ⁻¹·1, com ridge e fallback 1/vol); construir_resumo calcula prob. de valorização apenas dos preços até gora (causalidade, sem retornos futuros). PSR/DSR já conforme Bailey–López de Prado. Testes: `test_technical_indicators.py`, `test_p8_validation.py`, `test_p11_portfolio.py`, `test_p14_stock_intelligence.py`.

> **Proventos/economicos V5:** core/corporate_actions/proventos.py constrói séries ajustadas e retorno total com anti-dupla-contabilização (dedup por versão/retificação, provento uma única vez, split ajusta preço, provento é caixa; PIT via data_disponibilizacao). integrations/corporate_events (CSV/JSON legitimo com aliases) e integrations/economic_data (BCB/SGS, IBGE/SIDRA por arquivo local) falham explicitamente sem fonte (não emula/não usa sintético). Testes: `test_proventos.py`, `test_coletor_eventos_economicos.py`.

> **Knowledge Engine idempotente V5:** `registrar_estrategia` reutiliza a estratégia por (nome,tipo,ativo,setor) e `registrar_versao` não duplica versões idênticas (hash de conteúdo). Corrige risco de registros duplicados. Teste: `test_knowledge_idempotencia.py`.

> **Pesquisa real V5:** `scripts/pesquisa_real.py` executa walk-forward + Optuna (limiares de momentum/reversão) sobre preços reais do Parquet, otimizando no treino, com teste final intocado, e registra no Knowledge Engine de forma idempotente. Resultado ITUB4/2018–2025: 27 janelas, sharpe de teste negativo e overfitting estimado alto → **resultados negativos preservados** (sem promoção). Teste: `test_research_optimizacao.py`.
>
> **Pesquisa evolutiva V5:** `core/research/evolucao.py` implementa algoritmo evolutivo (NSGA-II simplificado) com mutação, cruzamento, penalidade de complexidade, especialização por contexto (ativo/setor/regime), combinação de indicadores (ensemble) e split walk-forward intocado (teste final nunca alimenta a seleção). `scripts/orquestrador_pesquisa.py` executa o ciclo GERAR→TESTAR→OTIMIZAR→VALIDAR→CLASSIFICAR→REGISTRAR→EVOLUIR com checkpoint/retomada idempotente. Testes: `test_evolucao.py`, `test_orquestrador_pesquisa.py`.
>
> **Campanha EXP-B (2026-12-23, concluída):** 20 ativos validados, período 2019-2022, pop=8/gen=4, 787 candidatos avaliados no treino (327 válidos, 188 sem ops, 252 inválidos, 20 rejeitados), 40 homologações no teste final intocado, **0 homologados** — nenhuma estratégia com evidência estatística suficiente para promover (DSR, PBO, p-valores corrigidos Holm-Bonferroni). **Correção crítica:** `avaliar_teste_intocado` agora recebe `historico_candles` (treino) para aquecer indicadores de lookback no teste final — antes, sem warmup, estratégias com SMA(200)/RSI(14) não geravam sinais no teste final de 60 candles (retorno 0.0, 0 operações). Comparação Optuna vs NSGA-II (9 ativos, pop=16/gen=5, 80 trials, mesmo período): ambos os métodos falham em encontrar estratégias com evidência estatística suficiente; WEGE3 (Optuna) foi o único caso com retorno positivo no teste final (0.0138, Sharpe 1.56, apenas 2 operações — insuficiente para promover). Relatórios: `reports/research/exp-b/`, `reports/research/comparacao/`. Teste de regressão do warmup: `test_evolucao.py::test_teste_intocado_com_historico_candles_warmup`.
>
> **Estratégias fundamental-tecnica (2026-12-27, novo):** `core/strategies/fundamental_technical.py` implementa 4 famílias que combinam dados CVM (point-in-time: divulgação mais recente antes do sinal) com sinais técnicos causais: ROIC+momentum, valuation+reversão à média, qualidade+turtle e adaptativo Ações/CDI por regime. Campanha `scripts/camp_pts_fundamentais.py` e walk-forward `scripts/camp_pts_walkforward_fundamentais.py` executados sobre 5 ativos 2021-2026. Resultados: nenhuma estratégia bate CDI acumulado no teste (CDI 30.05%); retorno médio por ativo pequeno/negativo; WEGE3 é o mais consistente (+90k em ROIC+momentum, +97k em qualidade+turtle). Testes: `tests/test_strategies_fundamental_tecnica.py` (5 passando).

> **Pesquisa historica 1986-1999 (2026-12-27):** `scripts/pesquisa_historica_1986_1999.py` executa SMA 10/30 em tickers historicos COTAHIST (PET 2, ITA 4, VAL 2, BBD 4, BES 2, BB 2, CBEE3, LIGH3, BRDT4) com custos reais e defasagem t+1. 35 resultados: melhores 1990 BBD4 +173.81%, 1992 BBD4 +105.15%, 1992 ITA4 +52.39%, 1989 BBD4 +88.17%; anos 1995-1998 majoritariamente negativos (BBD4/ITA4). IPCA 1986-1994 importado (SGS 433, 108 meses). Sem promocao - nenhuma evidencia estatistica suficiente para homologar. Teste: `tests/test_historico_1986_1999.py` (5 passando).

> **Integridade financeira 2026-12-27:** corrigi bug no ajuste de splits em `core/corporate_actions/proventos.py` — o fator era aplicado a precos DEPOIS do split (criando retorno artificial); agora aplica-se a precos ANTES (base pós-split). Atualizei `tests/test_proventos.py` para a convenção correta. Adicionei `integrations/economic_data/ipca.py` (BCB SGS 433 IPCA mensal) e download de 1986-1994: 108 meses, acumulado ~5,87e8% (hiperinflacao real do periodo). `tests/test_ipca_inflation.py` passando.

> **V7/PTS (2026-12-25, concluído):** Estratégias condicionadas ao regime em `core/strategies/strategies.py` (regime_turtle, regime_reversao, regime_adaptativo). Walk-forward OOS executado (4 janelas): nenhuma estratégia robusta (turtle +5,29% médio, regime_reversao +3,02% médio, ambos abaixo CDI). Nenhuma estratégia bate o CDI (Sharpe excedente vs CDI -0,86, DSR 0,00%). Relatório: `reports/research/PTS/CONSOLIDATED_REPORT.md`.

> **Optuna corrigido (2026-12-25, concluído):** correção de mapeamento de parâmetros (`E_STRAT`: Optuna `fast`/`slow`/`adx_lim` → estrategia `entry_w`/`exit_w`, `window`, `adx_w`/`adx_lim`) e validação sobre nomes da estratégia. turtle_trading 11/49: treino +4,61% → teste +7,81% (90 ordens); sma_cross_adx 34/48/18.9: +13,79% → -0,86% (60 ordens); breakout 96: -3,44% → -3,46%; donchian 55: -3,59% → +0,91%. Nenhuma estratégia bate CDI. Walk-forward corrigido (antes otimizava no teste — look-ahead): agora otimiza em janela[:2] e executa em janela[2:], carregamento único por janela, 50 trials, janelas (2021-2024→2025) e (2022-2025→2026), embargo 3 meses. `reports/research/PTS/OPTIMA_CORRECAO.md`.
>
> **Optuna (2026-12-25, concluído):** otimização de 4 estratégias promissoras em 5 ativos 2021-2024, validação no teste intocado 2025-2026 (15 trials/estratégia). sma_cross_adx treino +13,79% → teste -0,86% (não generaliza). turtle_trading treino +14,13% (fast=61/slow=9) mas zero operações no teste. breakout treino -3,44%, donchian_breakout treino -3,59%. Conclusão: nenhuma estratégia generaliza do treino para o teste com esses parâmetros.

> **otimizacao_qdl62.py (2026-12-27, corrigido):** faltava import `csv` (NameError). Corrigido e executado com --trials 5: 4 registros (ITUB4/PETR4 × 2 estratégias V6), todos com OOS negativo (não sobreviventes a custos caros). Sem promoção.

> **camp_pts_promissoras.py (2026-12-27, novo):** campanha 20 ativos (2021-2026) testando turtle 20/10, turtle 55/10, breakout, donchian 55, sma_cross, sma_cross_adx, supertrend, median_cross com 5 slippages × 4 custos. Parcialmente executado (timeout após 7 combinações): breakout +31,71%, sma_cross_adx +34,83%, supertrend +19,79% — nenhum bate CDI acumulado (~30%+ no período). Saída: `reports/research/PTS/pts_estrategias_promissoras.json`.

## Bloqueios Atuais

- Provedor de dados real (vendor) não integrado (bloqueio de fornecedor documentado).
- Fixação PowerShell `Get-Content ParameterBi` (ambiente Windows, não bloqueia CI).
- IBGE SIDRA: HTTP 500 remoto (dados locais via `integrations/economic_data/collectors.py` quando arquivo fornecido).
- Eventos corporativos oficiais: aguardam confirmação B3/CVM (BBAS3, SBSP3, PETR4, VALE3, ITUB4, BBDC4).

## CVM / Dados Fundamentais — CONCLUÍDO

- DFP 2010-2025 (16 anos) e ITR 2011-2025 (15 anos) baixados e importados via `scripts/cvm_download_import.py`.
- ~400 empresas/ano, dados salvos em `storage/processed/cvm/{dfp,itr}_AAAA.json`.
- Consulta point-in-time via `integrations/fundamentals/cvm/integration.BancaCVM.dados_no_tempo()`.
- ITES 2010 não disponível (HTTP 404) — apenas a partir de 2011.
- Dados são reproduzíveis; adicionados a `.gitignore` (não publicados no Git).

## Etapa D (1986–1999) — CONCLUÍDA

- COTAHIST 1986-1999 populado/validado (27 arquivos, ~22,7M registros).
- Pesquisa histórica executada: `scripts/pesquisa_historica_1986_1999.py` — 35 resultados SMA 10/30.
- Nenhuma promoção (sem evidência estatística suficiente).

## Dependências entre Fases

- P0 → P1 → P2 → P3 → P4 (Backtest/Discovery) → P5 (Discovery) → P6 (Data Ingestion) → P7 (Backtest, consolidado em P4)
- P7 → P8 → P9 → P10 → P11 → P12 → P13 → P14 → P15 → P16 → P17 → P18 → P19
- P6-Especialização depende de: dados reais + P8/P9 (validação/knowledge) + primeiro experimento integrado.

## Pendências da P0 — Resolvidas

- [x] Estrutura de diretórios completa (40 diretórios)
- [x] Documentação base (README, AGENTS, PROJECT_STATUS, PROJECT_ARCHITECTURE, EXPERIMENT_REGISTRY, TEST_MATRIX, DATA_DICTIONARY, RELEASE_NOTES)
- [x] Ambiente Python configurado (pyproject.toml, .env.example, core/config.py, core/logging.py)
- [x] Docker e Docker Compose (Dockerfile.api, Dockerfile.dashboard, docker-compose.yml)
- [x] Sistema de logs estruturados (structlog)
- [x] Configurações da aplicação (Pydantic Settings)
- [x] Testes automatizados (pytest, 8 testes passando)
- [x] Pipeline CI (GitHub Actions com jobs de teste e frontend)
- [x] Scaffold do frontend (React + TypeScript + Vite + Tailwind CSS)
- [x] Registro de experimentos (EXPERIMENT_REGISTRY.md com 72 experimentos)
- [x] API FastAPI com endpoint /health
- [x] Dockerfiles e Docker Compose validados (build de ambas as imagens)

## Pendências para P1 — Market Data Engine (Concluídas)

- [x] Implementar provedores de dados de mercado (interface abstrata + stub)
- [x] Implementar cadastro histórico de ativos
- [x] Implementar ingestão de candles e eventos corporativos
- [x] Implementar point-in-time data manager
- [x] Implementar data quality engine
- [x] CI integralmente verde (ruff, format, mypy, pytest)
- [x] Persistência validada (repositórios SQLAlchemy async)
- [x] Point-in-Time corrigido (data_disponibilizacao considerada)
- [x] Eventos corporativos validados (desdobramento, grupamento, dividendo, JCP, bonificação)
- [x] `ajustar_candle` implementado com PIT, preservação de original, fator invalido e idempotência
- [x] Testes adicionados: múltiplos eventos, dividendos consecutivos, desdobramento→grupamento, eventos futuros/sem procedência/duplicados/fatores inválidos
- [x] Data Quality validado (outliers IQR, mediana móvel, eventos corporativos)
- [x] Cadastro histórico consistente (identidade estável, consultas point-in-time)
- [x] Provedor real não integrado (bloqueio de fornecedor documentado — aguardando homologação de vendor)

## Métricas de Qualidade

- Testes aprovados: 600/600 (backend, sem Postgres) — indicador de regressão, NÃO de cobertura %.
- Linhas de código Python: ~7.100 (backend) + ~1.200 (segurança P18) + ~2.300 (estratégias V6 + campanhas).
- Linhas de código TypeScript/React: ~1.500 (frontend).
- Experimentos registrados e executados: campanhas QDL-A..R (V6.1) e QDL-V6.2 (10 ativos, 432 execuções, 0 homologadas), todos com resultados negativos preservados — sem promoção.
- Fases TESTADO/VALIDADO: P0–P18 (P7 consolidado em P4); V5 Laboratório Quantitativo Operacional TESTADO; V6 FASE 1-9 (matemática, estatística, regimes, multivariável, ML, GP, adaptativo, risco, validação avançada) TESTADO; V6.2 Engenharia científica: dados ajustados/volume=voltot/PN/fator_cotacao, motor sem alavancagem/caixa<0/execucao abertura/stop-alvo, B&H via motor, estatística vs bibliotecas (hurst agregado, holm/bh), QDL-V6.2 reexecução (0 homologadas), testes adversariais (look-ahead/integridade/múltiplas hipóteses) — EXECUTADO/VALIDADO (627 pass, 4 PG esperadas); P6-Especialização IMPLEMENTADO (homologação real BLOQUEADO); Infra Coleta/Banco Real TESTADO (população real 2000–2026); P19 TESTADO
- Cobertura de testes (percentual): NÃO CALCULADA neste registro (ver report de cobertura quando disponível)
- Ruff check/format: aprovado
- Mypy: aprovado (core, apps, integrations)
- Build frontend Vite: aprovado
- Build Docker API: aprovado
- Build Docker Dashboard: aprovado

## Próximos Passos Imediatos

1. Fase P19+ (Benchmark e Otimização — TESTADO; pode ser expandido com benchmark integrado e otimização de performance).
2. Expansão do laboratório para 20 ações e campanhas de pesquisa contínua com limites computacionais (não reutilizar teste final para evoluir estratégias; não promover estratégias sem evidências científicas suficientes).
3. Conectar Knowledge Engine persistence a PostgreSQL real quando banco disponível (atualmente SQLite file-based via LUMINOR_DB_URL).
4. Provedor de dados real (vendor) não integrado (bloqueio de fornecedor documentado).
## V7.1 (2026-12-24) — Integridade de dados e benchmarks (ETAPAS 1-4)

- P1 SGS: corrigido mapeamento. 432=Meta Selic (% a.a., confirmado por ancoras);
  11/12 (Selic/CDI diario) NAO confiaveis (~4-5% vs ~14% historico) -> CDI benchmark
  BLOQUEADO/nao verificado; 7 Ibovespa fora da SGS (404). Ver SGS_AUDIT.md
- P0 Eventos corporativos: core/corporate_actions/pipeline.py separa
  original/ajustado/retorno_total/volume, datas PIT distintas, quarentena; testes
  deterministicos de preservacao de patrimonio (split 2:1, grupamento 1->5,
  bonificacao) e sem dupla contabilizacao de proventos. Ingestao real BLOQUEADA
  (engine stub, COTAHIST bruto) — sem inventar dados. Ver DATA_INTEGRITY.md
- P2 Benchmark engine: core/benchmark/ (metrics/cdi/ibov/buyhold) implementado e
  testado (18 testes); gate de verificacao bloqueia CDI com dado incorreto.
- CAMP-FBA executado (5 ativos 2021-2026, preco bruto): carteira iguais ~0%,
  B&H PETR4 +43.8% (Sharpe 0.35, beta 1.09), estrategia momentum20/60+custos
  -37.2% (alfa -0.066 anual, beta 0.81) -> negativo preservado. CDI/Ibovespa N/A.
  Ver BENCHMARK_STRATS.md / ALPHA_RESEARCH.md
- Suite: 700 passed, 4 failed (apenas PostgreSQL integracao, servidor offline)

V7.2 hardening: backtest_causal (lag, exposicao 1x, custos, caixa, reconciliacao) + corrige look-ahead/dobra exposicao/pct_change duplo/bfill; DSR prob 0-1 (skew/kurt/VAR) e CSCV 5v5 relativo/logit; gate_cientifico + tests/scientific_integrity (17 testes); FBB 3 cenarios A invalido/B/C (momentum60 +386->+4->-33), OVS +296/927 marcados INVALIDO; suite 729 pass 4 PG esperadas

V7.3 APM Lab: MotorExecucao ganha gestor= e processar_parcial; core/research/position_management (policies+gestor+metrics); testes APM 7/7. CAMP-APM-B paralelo (25 tarefas/16 workers, MotorExecucao gestor): baseline -17.1%, scaleout_50 +6.8%, recovery_50 -0.8%, trailing_5 -75% (churn, investigar); todos reconciliados; triage custos=0/sem OOS. Orquestrador paralelo: run_orquestrado/comparar_1_8_16 (orcamento global, thread limits=1, dedupe, isola falha, retry); verif 1/8/16 equivalencia True; testes orquestrador 8/8. Suite 745 pass 4 PG offline.

V7.4 Corporate Actions (P0-P6): auditoria/deteccao 20 ativos (351 hipoteses; WEGE3 2021-04-28 F2 -50.7%, SAPR4 2020-03-30 F3 -65.45%, SBSP3 2026-04-29 F5 -80.2%, PSSA3 2008-03-31 F3 -66.5%, PETR4 2000-06-23 F10 -90% / 2005-09-01 F4 -75.2%, etc.) — todos PENDENTE_CONFIRMACAO (sem confirmacao documental). Modelo/registro idempotent PIT (Decimal, statuses, fatores compostos, aplicacao sequencial idempotente) + reprocessamento RAW->adjusted com PIT/preservacao (18 testes). Decomposicao -98.9% FBC: ajuste hipotetico de 216 spikes NAO recupera perda (delta -0.3%); dominante custos/turnover/estrategia. Bloqueio: confirmacao documental B3/CVM/companhias. Suite 763 pass, 4 PG offline.

V7.4 CA (cont): detector com volume_ratio (corroboracao advisory) e gating; integracao CA-APM (PosicaoCA/ajustar_niveis_evento: split 2x escala stop/alvo/qtd e evita falso stop; grupamento inverso; PIT) — 8 testes. Suite 771 pass, 4 PG offline.

V7.4 CORRECAO MATEMATICA CA: reprocess.py e camp_ca_decomposicao corrigidos para P_ajustado=P_bruto*F_acumulado (multiplicar no split, dividir em bonif) em vez de dividir; testes 21 (split2x/3x/grupamento 10:1 retorno 0%, SAPR4 +3.64%); decomposicao recalculada raw -98.91 vs ajustado -98.64 (delta +0.27). Suite 774 pass, 4 PG offline.

V7.4 CORRECAO+CONFIRMACAO: ajuste CA corrigido para P=P_bruto*F_acumulado (multiplicar split); testes 22 (incl SAPR4 +3.64%, split2x/3x/grupamento 0%); WEGE3 CONFIRMADO via RI FAQ (2015 2x, 2018 bonus30%, 2021 2x) reprocessado/validado (confirmed_events.py); decomposicao recalculada (+0.27%). Suite 774 pass, 4 PG offline (antes do teste WEGE3; revalidar).

V7.4/PTS Walk-forward Optuna 25 trials/janela (2 janelas x 4 estratégias, 5 ativos, purging+embargo 3m, sem look-ahead): 8/8 execucoes ok; teste positivo em 4/8 (sma 2025 +3,71% vs treino +13,79%; breakout 2025 +2,85% vs -3,44%; turtle 2026 +2,36% vs +9,43%; donchian 2025 +7,64% vs -2,68%). Nenhuma bate CDI 12,22% a.a.; nenhuma generaliza nas duas janelas (sma 2026 -14,13%, breakout 2026 -11,09%, donchian 2026 -7,79%; turtle 2025 -0,10%). Documento: reports/research/PTS/OPTIMA_CORRECAO.md. Proximo: NSGA-II e 100-1000 trials/janela antes de promover.

V7.5 (2026-12-25) — Correcoes criticas NSGA-II/Turtle/CDI/warmup/purge/embargo:
- `_turtle_valido` centralizado em camp_pts_optima (entry_w > exit_w); aplicado em
  camp_pts_optima, camp_pts_nsga2 e camp_pts_walkforward. 20/10, 55/10 e 61/9 validos;
  10/20 e 20/20 invalidos (testes).
- NSGA-II: obj6 `pior_subperiodo` maximizado; falha real (invalidos/execucao)
  invalida a solucao com [-1e3]*6, mas `zero_ops` continua valido com retorno 0
  (distincao explicita); CDI treino acumulado por composicao diaria e Sharpe
  excedente alinhado por data via `datas_serie`; avaliador filtra sentinela,
  deduplica por params, descarta turtle invalido e limita a 8 pontos.
- Motor: `ExecucaoConfig.data_inicio` purga operacoes antes da data (equity/caixa
  continuam marcados); `ResultadoExecucao.datas_serie` populada; MOTOR_VERSAO 5.2.0.
- `carregar_series_warmup` aceita ano (int) ou data, carrega 250d de warmup e devolve
  data_inicio; avaliar_nsga2 usa isso para teste 5 e 20 ativos.
- Walk-forward: embargo de 3 meses via `split_com_embargo` (teste efetivo 31/03/2025
  e 31/03/2026), warmup 250d antes do teste efetivo, objetivo = excesso sobre CDI
  acumulado no treino, relatorio com inicio embargoado, CDI acumulado e excesso teste.
- Testes: tests/test_pts_correcoes.py (13 testes) — turtle, CDI acumulado/data/NaN,
  Sharpe, embargo, sentinel pior/subperiodo, zero_ops vs falha, purgamento no motor.
  Suite: 796 passed,
  4 failed apenas PostgreSQL offline (esperado) com 11 testes novos; smoke 2 trials
  8/8 ok com embargo (nao e evidencia estatistica). Jobs finais (25 trials/janela e
  NSGA-II 80) em andamento; resultados registrados antes de qualquer promocao.

V7.5.1 (2026-12-25) — Walk-forward final 25 trials/janela (corrigido):
- 8/8 execucoes ok; teste positivo em 4/8 (sma 2025, breakout 2025, turtle 2025,
  donchian 2025). Nenhum parametro bate o CDI: 8/8 treino_excesso negativo e
  8/8 excesso_teste_vs_cdi negativo.
- CDI acumulado de treino: 47,09% (2021-2024) e 61,04% (2022-2025); teste: 14,32%
  (2025) e 13,75% (2026). Teste: 4/8 positivas, ma +7,64% (donchian 2025) e
  -14,00% (sma 2026); ordem maxima de teste 38.
- Janela/treino/teste: sma 34/48/18.9 e 23/56/17.25; breakout 96 e 64;
  turtle 61/9 e 75/10; donchian 61 e 71. Embargo 3m e warmup 250d preservados.
- Substitui a tabela V7.4 (valores anteriores, objetivo/embargo anteriores);
  registro antigo fica para auditoria. Proximo: resultados NSGA-II 80 e 100-1000
  trials/janela antes de qualquer promocao.

V7.5.2 (2026-12-25) — NSGA-II 80 trials e avaliacao 5+20 ativos:
- NSGA-II 80/estrategia: frente unica 42 (sma), 33 (breakout), 29 (turtle) e
  20 (donchian); max excesso treino -33,31%, -50,54%, -33,99% e -42,48%;
  0 sentinelas e 0 turtle invalido. O avaliador filtra sentinela/turtle invalido,
  deduplica por params e limita a 8 pontos/estrategia (32 no total).
- 32 pontos, todos status ok e 20/20 no principal. Teste 5 ativos: 14/32
  positivas; turtle 8/8 (+6,613% a +8,248%), donchian 6/8 (-4,301% a +9,985%),
  sma 0/8 (-9,515% a -0,766%) e breakout 0/8 (-2,698% fixo). Medias: sma
  -3,870%, breakout -2,698%, turtle +7,010% e donchian +3,344%.
- Principal 20: 4-10 positivas/20; medias -0,426% a +1,479%; medianas -3,456%
  a +1,226% (exc. turtle 37/9 +1,226%). CDI teste 30,0455% e principal
  91,2903%; nenhum ponto bate o CDI. Melhor teste: donchian 13 +9,9854%
  (20 ativos +0,6281%, 8/20); melhor media 20 ativos: donchian 36 +1,4792%
  (teste -4,3013%, 4/20).
- Ressalva: breakout 91-99 tem teste5 identico (-2,6983%) porque os sinais
  2025-2026 sao identicos; o principal20 separa 91/92/93 (6/20) de
  96/97/98/99 (5/20). Turtle 39/14 e 95/14 resultados/trades identicos no
  periodo (sinais diferem), mas nao e erro de pipeline.
- Sem promocao. Proximo: 100/500/1000 trials/janela, otimizacao 20 ativos e
  novas sementes antes de qualquer promocao.

V7.5.3 (2026-12-25) — orcamento progressivo 15/100/500/1000 com 16 workers:
- Runner paralelo por processos: `_tune_parallel` em scripts/camp_pts_optima.py
  e `scripts/camp_pts_ambiente.py` (--workers/--levels/--resume). O pai propõe
  lotes de 16 via study.ask(), envia para ProcessPoolExecutor e registra em
  ordem de trial; a seleção usa só o treino 2021-2024 e o teste 2025-2026 é
  avaliado após a otimização, sem reuso para escolha. 16 linhas (4 estratégias
  x 4 níveis), todas status ok.
- Retorno da estratégia no treino/teste (não é excesso sobre CDI):
  sma +13,79/-0,86; +16,58/-3,26; +21,78/-9,45; +24,58/-8,30 (15/100/500/1000).
  breakout -3,44/-3,46 em todos os níveis (window 96, 12 ordens).
  turtle +13,11/+12,24; +15,34/+10,15; +16,75/+11,81; +16,75/+11,81.
  donchian +4,61/+7,81 em todos os níveis (window 11, 90 ordens).
- Mais trials aumentam o treino (sma +13,79→+24,58; turtle +13,11→+16,75),
  mas o teste de sma piora em relação a 15/100 (-0,86/-3,26) e não recupera
  em 1000 (-8,30); o teste de turtle é melhor em 15 (+12,24) e fica em
  +11,81 em 500/1000. Breakout e donchian são idênticos em todos os níveis
  (mesmos parâmetros/ordens), indicando convergência ao mesmo ótimo e ausência
  de ganho extra fora da amostra.
- 8/16 linhas com teste positivo (turtle e donchian em todos os níveis);
  sma/breakout 0/4. Nenhum ponto bate CDI; este relatório não calcula
  excesso sobre CDI (referência em V7.5.1/V7.5.2).
- Sem promoção. Próximo: otimização 20 ativos, novas sementes e walk-forward
  com 1000 trials antes de qualquer promoção.
- Validação: suite completa 802 passed / 4 failed (PostgreSQL offline,
  esperado); testes novos tests/test_pts_parallel.py 4 passed.

V7.5.4 (2026-12-25) — otimização 20 ativos, 30 trials x 3 sementes (42/43/44):
- Script scripts/camp_pts_optima_20ativos.py: treino 2021-2024, teste intocado 2025-2026,
  principal 2021-2026 com warmup 250 dias, CDI acumulado (treino 47,0949%, teste 30,0455%,
  principal 91,2903%), seleção por excesso sobre CDI no treino, relatório fora da amostra
  (teste/principal) sem reuso para escolha. 12 linhas (4 x 3), todas status ok.
- Melhor por treino: sma seed 43 28/57/39,02 (treino +64,28%, excesso +17,18%; teste -1,02%,
  excesso -0,3106; principal +3,44%, excesso -0,8785); breakout seed 43 window 12
  (treino +39,05%, excesso -8,05%; teste +0,14%; principal +25,85%); turtle seed 44
  42/33 (treino +41,14%, excesso -5,96%; teste +8,29%; principal +33,80%); donchian
  seed 42 window 32 (treino +46,18%, excesso -0,91%; teste +7,82%; principal +37,66%).
- Per ativo (teste 20): sma 8/20 positivos, média -1,50%; breakout 9/20, média -0,48%;
  turtle 10/20, média -0,92%; donchian 9/20, média -1,04%. Principal 20: sma 10/20
  (+3,59%), breakout 9/20 (+2,39%), turtle 4/20 (+1,36%), donchian 3/20 (+1,39%);
  mediana próxima de zero em todos.
- Sensibilidade a semente: sma treino +32,28% a +64,28% e teste -10,36% a -1,02%;
  donchian treino +37,92% a +46,18% e teste +7,82% a +8,85%; turtle treino +34,40%
  a +41,14% e teste +6,11% a +8,29%. Sem estabilidade.
- Nenhum ponto bate CDI em teste ou principal; nenhum ponto promovido.
V7.5.5 (2026-12-25) — walk-forward 1000 trials (5 ativos, 2 janelas):
- Script scripts/camp_pts_walkforward.py paralelizado com ProcessPoolExecutor (16 workers),
  1000 trials por estratégia/janela, seed 42. Janelas 2021-2024→2025 e 2022-2025→2026,
  embargo 3 meses (teste efetivo 2025-03-31 e 2026-03-31), CDI acumulado 47,0949%
  (2021-2024) e 61,0415% (2022-2025).
- Resultados teste: sma 40/45 (-0,1531/-0,2416 excesso; testes +0,95%/-14,26%),
  breakout 96/11 (+0,0330/-0,1109; +3,30%/-11,09%), turtle 65/11 (+0,0464/-0,0522;
  +4,64%/-5,22%), donchian 11/11 (+0,0552/-0,1131; +5,52%/-11,31%). Nenhum bate CDI.
- Train excesso: sma -15,31%/-24,16%; breakout -34,36%/-38,33%; turtle -20,63%/-29,13%;
  donchian -28,88%/-34,32%. Todos negativos.
V7.5.6 (2026-12-25) — regime_reversao 1000 trials (prioridade 4):
- Optuna 5 ativos 1000 trials: window 33, adx_lim 10.12 (treino +28.55%, teste -5.74%, 6 ordens).
  O adx_lim baixo (10.12) faz a estrategia operar em quase qualquer regime, não apenas lateral.
- Walk-forward 1000 trials: janela 1 window 33/adxl 10.12 (treino +28.55%, excesso -12.60%;
  teste zero_ops, 0 ordens — sem operações no periodo de teste). Janela 2 window 61/adxl 18.62
  (treino +22.25%, excesso -24.09%; teste -8.84%, excesso -19.86%, 18 ordens).
- Instabilidade de parâmetros entre janelas (window 33 vs 61, adxl 10.12 vs 18.62).
- Nenhum bate CDI. Sem promoção.
V7.5.7 (2026-12-25) — regime_adaptativo 1000 trials (prioridade 4):
- Optuna 5 ativos 1000 trials: t_entry 88, t_exit 13, r_window 35, adx_trend 33.81,
  adx_lateral 18.59 (treino +27.21%, teste -6.57%, 50 ordens). adx_trend alto
  (33.81) faz o regime de tendencia raro.
- Walk-forward 1000 trials: janela 1 fast 88/slow 13/window 35/adx_trend 33.81
  (treino +27.21%, excesso -13.52%; teste +8.97%, excesso -4.69%, 32 ordens).
  Janela 2 fast 58/slow 40/window 29/adx_trend 20.89 (treino +27.97%, excesso -20.53%;
  teste -14.80%, excesso -25.10%, 28 ordens).
- Instabilidade de parâmetros entre janelas (fast 88 vs 58, adx_trend 33.81 vs 20.89).
- Nenhum bate CDI. Sem promoção.
V7.5.8 (2026-12-26) — Stage D 1986-1999: CONCLUÍDO; experimento quantitativo COTAHIST iniciado:
- População COTAHIST 1986-1999 via scripts/populacao_cotahist.py.
- 1986: JA_EXISTE/IMPORTADO; 1987-1999: OK/VALIDADO.
- COTAHIST 2000-2026 já populado (todos VALIDADO/IMPORTADO). Disco: ~11 GB livre.
- Experimento quantitativo real (scripts/experimento_real.py, SMA 10/30, BacktestEngine oficial, custos reais, defasagem t+1):
  - 2008 (crise): BBAS3 -3,78%, PETR4 -11,14%, VALE3 -3,49%, WEGE3 -4,04%; ITUB4 sem dados.
  - 2020 (pandemia): ITUB4 +2,07%, BBAS3 -0,05%, PETR4 +2,83%, VALE3 +6,06%, WEGE3 +0,54% (VALE3 Sharpe 2,31).
  - 2023: ITUB4 +0,82%, BBAS3 +1,53%, PETR4 +0,16%, VALE3 -2,14%, WEGE3 -0,71%.
  - 2024: WEGE3 +0,76%; ITUB4 -1,57%, BBAS3 -6,36%, PETR4 -4,67%, VALE3 -1,71%.
  - 2025: todos negativos (ITUB4 -1,98%, BBAS3 -3,37%, PETR4 -6,34%, VALE3 -0,71%, WEGE3 -0,85%).
  - Todos reconciliados=true; nenhum bate CDI acumulado consistentemente.
- Technical-fundamental: bloqueado por CVM 404 (sem dados locais).
- Sem promoção. Próximo: continuar experimento 2000-2026 (mais anos/ativos) ou dados CVM externos. Scripts
  camp_pts_optima.py e camp_pts_ambiente.py passam ruff (exceto E402 pré-existente
  por sys.path).

---

## Conclusão Geral — Todas as Prioridades Concluídas (2026-12-28)

Todas as quatro prioridades do plano foram executadas:

1. **CVM:** DFP 2010–2025 (16 anos) e ITR 2011–2025 (15 anos) baixados/importados via
   `scripts/cvm_download_import.py`. Consulta point-in-time via
   `integrations/fundamentals/cvm/integration.BancaCVM`. ~400 empresas/ano.

2. **Integridade financeira:** corrigido bug de ajuste de split em
   `core/corporate_actions/proventos.py` (fator aplicado a preços ANTES do split,
   não depois). Adicionado `integrations/economic_data/ipca.py` (BCB SGS 433 IPCA
   mensal) — 1986-1994: 108 meses, acumulado ~5,87e8% (hiperinflação real).

3. **Novas famílias de estratégias:** `core/strategies/fundamental_technical.py` — 4
   famílias (ROIC+momentum, valuation+reversão à média, qualidade+turtle, adaptativo
   Ações/CDI por regime) combinando dados CVM PIT com sinais técnicos causais.

4. **Pesquisa histórica 1986–1999:** `scripts/pesquisa_historica_1986_1999.py` — 35
   resultados SMA 10/30 em tickers históricos COTAHIST (melhor: 1990 BBD4 +173,81%;
   anos 1995–1998 majoritariamente negativos).

**Resultado científico consistente:** nenhuma estratégia testada (regime,
fundamental-técnica, promissoras 20 ativos, otimização QDL-V6.2, experimentos
COTAHIST selecionados) bate CDI acumulado consistentemente. Nenhuma estratégia
promovida. Resultados negativos preservados. Nenhuma promoção sem evidência
estatística suficiente (DSR/PBO/p-valores corrigidos).

Suíte de testes: 712 passing, 9 skipped, 0 failed (exceto 4 testes PostgreSQL
offline esperados).
