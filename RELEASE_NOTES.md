# RELEASE_NOTES.md — Notas de Release

## v0.2.1 — 2026-12-22

### Fase P16 — Aprendizado Contínuo (Concluída)

#### Novidades
- **core/strategy_monitor**: pacote completo com `models` (HealthStatus, MonitorAction, DeterioracaoSignal, MonitoringObservation, StrategyHealthSnapshot, RollbackRecord, PromotionDecision, StrategyMonitorConfig), `metrics` (sharpe_ratio, max_drawdown, profit_factor, hit_rate, expectancy, compute_window_metrics), `detection` (detectar_deterioracao com guardrails estatísticos, histerese e mínimo de amostra), `health` (avaliar_saude com status NORMAL/ATENCAO/DETERIORADA/INCOMPLETO e ação recomendada), `decisions` (DecisoesMonitor com PromotionDecision e RollbackRecord imutáveis), `runner` (StrategyMonitorRunner com ciclo observação → health check → decisão).
- **Knowledge Engine**: `promover_estrategia` agora atualiza `ativa=True`, `versao_atual` e registra aprovador/evidências; `versao_recomendada` não recai sobre versão não promovida; `definir_homologacao` aceita `DESATIVADA`.
- **TradeLedger**: novo modelo em `core.execution.models` para atribuição de performance por estratégia/versão (pnl_realizado, motivo_saída, entry/exit preços); populado automaticamente por `MotorExecucao.executar`.
- **ResultadoExecucao/CarteiraPaper**: campos `strategy_id`, `version_id`, `trade_ledger` e `equity_curve`.
- **Testes**: 33 novos testes P16 (monitoramento, deterioração, rollback, promoção/rejeição). Suíte total: 436 testes passando.
- Ruff check e mypy aprovados em todos os arquivos modificados.

## v0.2.0 — 2026-12-21

### Fase P1 — Market Data Engine (Concluída)

#### Novidades
- **Provedores de dados**: Interface abstrata `MarketDataProvider` (ABC) com `StubMarketDataProvider` para desenvolvimento e testes. Modelos de dados: `Asset`, `Candle`, `CorporateAction`, `FundamentalData`, `EconomicIndicator`, `TemporalMetadata`, `ProviderInfo`, `ProviderType`, `AssetType`, `DataFrequency`.
- **Cadastro histórico de ativos**: Modelo `Ativo` com identidade estável (UUID), ticker, nome, setor, tipo, data de listagem, data de deslistagem, status, versão, origem. Consultas point-in-time via `obter_ativo_na_data()` e `obter_todas_versoes_por_ticker()`.
- **Repositórios**: `AtivoRepository`, `CandleRepository`, `EventoCorporativoRepository`, `FundamentalDadosRepository`, `IndicadorMacroRepository` com SQLAlchemy async (PostgreSQL). `CandleRepository.criar_ajustado()` preserva candles originais e registra linhagem (`candle_original_id`, `evento_corporativo_id`, flag `ajustado`).
- **Point-in-Time Manager**: `PointInTimeManager` com controle de acesso temporal. Considera `data_referencia`, `data_divulgacao` e `data_disponibilizacao`. Política explícita para campos ausentes (None = permitido). Filtro `filtrar_dados_acessiveis()` considerando todas as datas temporais.
- **Corporate Actions Engine**: Registro, listagem e consulta de eventos corporativos (dividendo, JCP, bonificação, desdobramento, grupamento, subscrição, fusão, incorporação, alteração de ticker). Cálculo de fatores de ajuste. `ajustar_candle()` persiste candles ajustados via repositório, preservando originais. Integridade do volume financeiro mantida após ajuste.
- **Data Quality Engine**: Validação OHLC, valores positivos, gaps temporais (considerando feriados), duplicidades, outliers de preço (método IQR), outliers de volume (mediana móvel), integridade referencial. Suporte a datas de eventos corporativos para evitar falsos positivos. Geração de relatório consolidado.

#### Alterações nos modelos
- `candles`: adicionadas colunas `volume_financeiro_original`, `candle_original_id`, `evento_corporativo_id`, `ajustado`.
- `ativos`: campo `ativo` (BOOLEAN) mantido para compatibilidade; `status` (ENUM: ativo, deslistado, incorporado) usado para consultas point-in-time.

#### Testes
- 65 testes pytest passando (35 unit + 30 integração).
- Cobertura: provedores stub, Point-in-Time, Corporate Actions, Data Quality, integração P1-PIT, Data Quality+PIT, eventos corporativos avançados, cadastro histórico.

## v0.1.0 — 2026-12-21

### Fase P0 — Fundação do Projeto (Concluída)

#### Novidades
- Estrutura inicial do repositório criada conforme MASTER_DEVELOPMENT_PLAN.md
- Documentação base completa: README.md, AGENTS.md, PROJECT_STATUS.md, PROJECT_ARCHITECTURE.md, EXPERIMENT_REGISTRY.md, TEST_MATRIX.md, DATA_DICTIONARY.md, RELEASE_NOTES.md
- Estrutura de diretórios para 4 camadas arquiteturais (40 diretórios)
- Registro de 72 experimentos (EXP-001 a EXP-072)
- Ambiente Python configurado: pyproject.toml, .env.example, core/config.py (Pydantic Settings), core/logging.py (structlog)
- Módulos core: market_data, historical_data, point_in_time, corporate_actions, technical_engine, statistical_engine, regime_engine, strategy_discovery, machine_learning, historical_replay, backtesting, validation, probability_engine, knowledge_engine, portfolio_optimizer, risk_engine, live_market, opportunity_engine, paper_trading, strategy_monitor
- Apps: api (FastAPI com endpoint /health), dashboard (React + TypeScript + Vite + Tailwind), research_console, worker
- Integrations: market_data_providers, fundamentals, economic_data, broker_adapters
- Docker: Dockerfile.api, Dockerfile.dashboard, docker-compose.yml (PostgreSQL, Redis, API, Worker, Dashboard)
- Testes: pytest.ini, tests/conftest.py, tests/test_p0_foundation.py, tests/test_lookahead_bias.py (placeholder P2), tests/test_technical_indicators.py
- CI: .github/workflows/ci.yml (jobs de teste Python e frontend)
- Scripts: setup.ps1, setup.sh
- .gitignore

#### Frontend (apps/dashboard)
- React 18 + TypeScript + Vite + Tailwind CSS
- React Router DOM para navegação entre páginas
- Páginas: Dashboard, Market Overview, Opportunity Ranking, Stock Analysis, Strategy Explorer, Portfolio Manager, Investment Simulator, Alerts, Data Status
- Componentes UI: Badge, Table
- Context: MarketDataProvider (WebSocket connection status)
- Serviços: API client com Axios
- Build Vite: aprovado
- ESLint: aprovado
- TypeScript typecheck: aprovado

#### Backend (Python)
- FastAPI com CORS configurado
- Pydantic Settings para configuração via variáveis de ambiente
- structlog para logging estruturado
- 8 testes pytest passando
- Ruff check: aprovado
- Ruff format: aprovado (47 arquivos)
- Mypy: aprovado (34 arquivos, sem erros)

#### Testes de Look-Ahead Bias
- test_lookahead_bias.py contém placeholders explícitos para a Fase P2
- Não considerado como validação de integridade temporal real
- Será substituído por testes reais na implementação do Historical Replay (P2)

#### Problemas Conhecidos
- Nenhum bloqueio crítico para a P0
- Testes de look-ahead bias são placeholders (serão implementados na P2)

#### Agradecimentos
Equipe de desenvolvimento Luminor Software.