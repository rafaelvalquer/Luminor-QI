# RELEASE_NOTES.md — Notas de Release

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