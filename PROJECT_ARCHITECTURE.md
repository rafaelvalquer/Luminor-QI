# PROJECT_ARCHITECTURE.md — Arquitetura do Sistema

## Visão Geral

O Luminor Quant Lab segue uma arquitetura em camadas com separação clara entre pesquisa e operação. As quatro camadas compartilham contratos de dados, versões e interfaces documentadas.

## Camada 1 — Data Intelligence

### Componentes

| Componente | Responsabilidade | Módulo |
|------------|-----------------|--------|
| Market Data Engine | Aquisição de cotações e negócios | core/market_data/ |
| Historical Data Engine | Armazenamento e consulta de dados históricos | core/historical_data/ |
| Fundamental Data Engine | Dados fundamentalistas (balanços, indicadores) | integrations/fundamentals/ |
| Economic Data Engine | Indicadores macroeconômicos | integrations/economic_data/ |
| Corporate Actions Engine | Eventos corporativos (dividendos, desdobramentos, etc.) | core/corporate_actions/ |
| Data Quality Engine | Validação e limpeza de dados | core/statistical_engine/ |
| Point-in-Time Data Manager | Controle temporal de dados | core/point_in_time/ |

### Contratos de Dados

Todos os dados devem conter:
- `data_referencia`: Data de referência do dado
- `data_divulgacao`: Data de divulgação pública
- `data_disponibilizacao`: Data de disponibilização no provedor
- `data_coleta`: Data de coleta pelo sistema
- `versao`: Versão do dado
- `origem`: Provedor de origem

## Camada 2 — Quant Research Engine

### Componentes

| Componente | Responsabilidade | Módulo |
|------------|-----------------|--------|
| Historical Market Replay Engine | Simulação temporal do mercado | core/historical_replay/ |
| Technical Analysis Engine | Indicadores e padrões gráficos | core/technical_engine/ |
| Statistical Analysis Engine | Análise estatística | core/statistical_engine/ |
| Market Regime Engine | Identificação de regimes de mercado | core/regime_engine/ |
| Strategy Discovery Engine | Descoberta automatizada de estratégias | core/strategy_discovery/ |
| Backtesting Engine | Simulação financeira | core/backtesting/ |
| Statistical Validation Engine | Validação estatística | core/validation/ |
| Machine Learning Engine | Modelos de ML | core/machine_learning/ |
| Probability Engine | Modelos probabilísticos | core/probability_engine/ |
| Knowledge Engine | Base de conhecimento | core/knowledge_engine/ |
| Portfolio Optimization Engine | Otimização de carteira | core/portfolio_optimizer/ |

### Princípio de Sem Look-Ahead Bias

O Historical Market Replay Engine deve bloquear:
- Consultas a candles posteriores à data da simulação
- Utilização de indicadores calculados com dados futuros
- Balanços ainda não divulgados
- Eventos corporativos conhecidos apenas posteriormente
- Composição histórica incorreta do universo de ações

## Camada 3 — Live Market Intelligence

### Componentes

| Componente | Responsabilidade | Módulo |
|------------|-----------------|--------|
| Live Market Engine | Conexão com provedores de dados ao vivo | core/live_market/ |
| Real-Time Scanner | Scanner contínuo de ativos | core/opportunity_engine/ |
| Opportunity Ranking Engine | Ranking de oportunidades | core/opportunity_engine/ |
| Strategy Selection Engine | Seleção de estratégias | core/strategy_discovery/ |
| Live Probability Engine | Probabilidades em tempo real | core/probability_engine/ |
| Risk Management Engine | Gestão de risco | core/risk_engine/ |
| Portfolio Advisor | Consultoria de carteira | core/portfolio_optimizer/ |
| Alert Engine | Sistema de alertas | core/live_market/ |
| Paper Trading Engine | Simulação de negociação | core/paper_trading/ |
| Strategy Health Monitor | Monitoramento de estratégias | core/strategy_monitor/ |

### Arquitetura de Atualização (Live Market Data)

1. **Ingestão**: Recebe dados do fornecedor
2. **Normalização**: Transforma para o padrão interno
3. **Market State**: Mantém estado atualizado dos ativos
4. **Indicator Update**: Recalcula indicadores afetados
5. **Intelligence Trigger**: Aciona modelos quando há novas informações
6. **Broadcast**: Publica atualizações no dashboard

## Camada 4 — Luminor Quant Intelligence Platform

### Componentes

| Componente | Responsabilidade | Aplicação |
|------------|-----------------|-----------|
| Dashboard | Visão geral | apps/dashboard |
| Market Overview | Visão geral da B3 | apps/dashboard |
| Stock Scanner | Scanner de ativos | apps/dashboard |
| Opportunity Ranking | Ranking de oportunidades | apps/dashboard |
| Stock Analysis | Análise individual | apps/dashboard |
| Strategy Explorer | Explorador de estratégias | apps/research_console |
| Portfolio Manager | Gestão de carteira | apps/dashboard |
| Investment Simulator | Simulador de investimentos | apps/dashboard |
| Alerts | Centro de alertas | apps/dashboard |
| Research Laboratory | Laboratório de pesquisa | apps/research_console |
| Performance Analytics | Análise de performance | apps/dashboard |
| Administration | Administração | apps/api |

## Separação entre Pesquisa e Operação

- O ambiente de pesquisa (apps/research_console, core/*) não pode alterar diretamente estratégias usadas pelo produto operacional.
- Toda promoção de estratégia deve passar por:
  1. Validação estatística (core/validation/)
  2. Versionamento (core/knowledge_engine/)
  3. Aprovação

## Stack de Tecnologia

### Backend (Python)
- FastAPI — API REST e WebSocket
- Pydantic — Validação de dados
- SQLAlchemy — ORM (PostgreSQL)
- DuckDB — Consultas analíticas
- Polars — Processamento de dados
- NumPy — Operações matemáticas
- Numba — Compilação JIT
- SciPy — Estatística e otimização
- scikit-learn — Machine Learning
- Optuna — Otimização de parâmetros

### Frontend
- React 18+
- TypeScript
- Vite
- Tailwind CSS
- Biblioteca de gráficos financeiros (a definir)
- WebSocket

### Infraestrutura
- PostgreSQL 15+ — Dados operacionais
- Redis 7+ — Cache e comunicação
- Docker, Docker Compose — Containerização
- GitHub Actions — CI/CD

## Diretório de Experimentos

Cada experimento (EXP-001 a EXP-072) deve conter:
- `hypothesis.md` — Hipótese
- `objective.md` — Objetivo
- `baseline.md` — Baseline
- `dataset.md` — Dataset utilizado
- `methodology.md` — Metodologia
- `code/` — Código do experimento
- `config/` — Configuração
- `results/` — Resultados
- `comparison.md` — Comparação com baseline
- `statistical_analysis.md` — Análise estatística
- `conclusion.md` — Conclusão
- `decision.md` — Decisão (Aprovado/Reprovado/Inconclusivo/Requer nova pesquisa)
- `next_hypothesis.md` — Próxima hipótese

Decisões possíveis: Aprovado, Reprovado, Inconclusivo, Requer nova pesquisa.
Nunca apagar experimentos reprovados.