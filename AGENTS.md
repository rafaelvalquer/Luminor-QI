# AGENTS.md — Instruções para Agentes de Desenvolvimento

Este arquivo orienta agentes de IA (como o Kilo) sobre como trabalhar neste repositório.

## Visão Geral do Projeto

O Luminor Quant Lab é uma plataforma de pesquisa quantitativa e inteligência de investimentos para a B3 (Bolsa de Valores Brasileira). O projeto segue o MASTER_DEVELOPMENT_PLAN.md com 19 fases (P0 a P19).

## Estrutura de Diretórios

- `apps/` — Aplicações: api, dashboard, research_console, worker
- `core/` — Engines centrais: market_data, historical_data, technical_engine, statistical_engine, regime_engine, strategy_discovery, machine_learning, historical_replay, backtesting, validation, probability_engine, knowledge_engine, portfolio_optimizer, risk_engine, live_market, opportunity_engine, paper_trading, strategy_monitor, point_in_time, corporate_actions
- `integrations/` — Provedores externos: market_data_providers, fundamentals, economic_data, broker_adapters
- `storage/` — Armazenamento: raw, normalized, processed, historical, metadata
- `experiments/` — Registro de experimentos (EXP-001 a EXP-072)
- `benchmarks/` — Testes de desempenho
- `tests/` — Testes automatizados
- `scripts/` — Scripts de utilitário
- `docker/` — Configurações Docker
- `docs/` — Documentação

## Stack Tecnológica

- Python 3.11+ (orquestração e pesquisa quantitativa)
- NumPy, Polars, DuckDB, SciPy, Numba, scikit-learn, Optuna
- FastAPI, Pydantic, WebSocket (backend)
- PostgreSQL, Parquet, DuckDB, Redis (banco de dados)
- React, TypeScript, Vite, Tailwind CSS (frontend)
- Docker, Docker Compose, GitHub Actions (infraestrutura)

## Regras Obrigatórias

1. Desenvolver até a conclusão de todas as fases.
2. Não parar após criar a arquitetura.
3. Não entregar apenas protótipos visuais.
4. Não utilizar dados fictícios em funcionalidades declaradas como concluídas.
5. Não declarar testes aprovados sem executá-los.
6. Não reduzir a qualidade para ganhar velocidade.
7. Não remover testes para fazer a integração passar.
8. Não ignorar falhas estatísticas.
9. Não utilizar informações futuras em pesquisas históricas (look-ahead bias).
10. Não promover estratégias sem validação.
11. Não criar dependências desnecessárias de GPU.
12. Não substituir componentes funcionais sem justificar tecnicamente.
13. Manter documentação atualizada.
14. Preservar resultados anteriores.
15. Registrar todas as pesquisas.

## Princípios de Pesquisa

- **Sem look-ahead bias**: Dados futuros nunca podem ser usados em simulações históricas.
- **Point-in-time**: Todo dado deve ter data de referência, divulgação, disponibilização, coleta, versão e origem.
- **Validação fora da amostra**: Estratégias devem ser testadas em dados não vistos durante o treino.
- **Descoberta automatizada**: A engine deve pesquisar novas combinações de indicadores, parâmetros e condições.

## Comandos Úteis

```bash
# Instalar dependências Python
pip install -e .

# Executar testes
pytest

# Executar testes com cobertura
pytest --cov=core --cov=apps --cov-report=html

# Linting (se configurado)
ruff check .

# Formatação (se configurado)
ruff format .

# Iniciar infraestrutura Docker
docker-compose up -d postgres redis

# Iniciar API
uvicorn apps.api.main:app --reload

# Iniciar frontend
cd apps/dashboard && npm run dev
```

## Documentação Obrigatória

Manter permanentemente atualizados:
- AGENTS.md
- MASTER_DEVELOPMENT_PLAN.md
- PROJECT_STATUS.md
- PROJECT_ARCHITECTURE.md
- EXPERIMENT_REGISTRY.md
- TEST_MATRIX.md
- DATA_DICTIONARY.md
- RELEASE_NOTES.md

## Fluxo de Desenvolvimento por Fase

Ao finalizar cada fase:
1. Executar testes.
2. Corrigir falhas.
3. Validar critérios de aprovação.
4. Documentar resultados.
5. Atualizar PROJECT_STATUS.md.
6. Registrar pendências.
7. Iniciar a próxima fase elegível.

Não interromper o projeto apenas porque uma fase foi concluída.

Se houver bloqueio de fornecedor, dados ou infraestrutura, implementar os componentes independentes, documentar o bloqueio e continuar o desenvolvimento possível, sem inventar resultados.

## Prioridade Absoluta

Qualidade matemática, estatística, científica e de engenharia acima da velocidade de implementação.