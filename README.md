# Luminor Quant Lab

Laboratório de Pesquisa Quantitativo e Plataforma de Inteligência de Investimentos em Tempo Real — B3.

## Visão Geral

O Luminor Quant Lab é uma engine quantitativa modular projetada para pesquisar o comportamento histórico do mercado financeiro brasileiro (B3), descobrir automaticamente estratégias de investimento, validar suas vantagens estatísticas e utilizar o conhecimento adquirido para identificar oportunidades em tempo real.

O projeto é composto por dois componentes integrados:

- **Luminor Quant Lab** — Laboratório de pesquisa para descoberta, desenvolvimento, teste, comparação, otimização e validação de estratégias quantitativas.
- **Luminor Quant Intelligence** — Plataforma de inteligência de investimentos para análise contínua do mercado, identificação de oportunidades e apresentação de recomendações quantitativas fundamentadas em evidências históricas.

## Arquitetura

O sistema é organizado em quatro camadas:

1. **Camada 1 — Data Intelligence**: Aquisição, normalização, armazenamento e distribuição de dados financeiros.
2. **Camada 2 — Quant Research Engine**: Pesquisa e desenvolvimento da inteligência quantitativa.
3. **Camada 3 — Live Market Intelligence**: Aplicação prática do conhecimento desenvolvido.
4. **Camada 4 — Luminor Quant Intelligence Platform**: Interface e experiência do usuário.

## Stack Tecnológica

| Camada | Tecnologias |
|--------|-------------|
| Processamento quantitativo | Python, NumPy, Polars, DuckDB, SciPy, Numba, scikit-learn, Optuna, Rust |
| Backend | Python, FastAPI, Pydantic, WebSocket |
| Banco de dados | PostgreSQL, Parquet, DuckDB, Redis |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Infraestrutura | Linux, Docker, Docker Compose, GitHub Actions |

## Estrutura do Repositório

```
Luminor_Quant_Lab/
├── apps/              # Aplicações (API, Dashboard, Research Console, Worker)
├── core/              # Engines centrais (40+ componentes)
├── integrations/      # Provedores externos (dados, fundamentos, corretoras)
├── storage/           # Armazenamento (raw, normalized, processed, historical, metadata)
├── experiments/       # Registro de experimentos (EXP-001 a EXP-072)
├── benchmarks/        # Testes de desempenho
├── tests/             # Testes automatizados
├── scripts/           # Scripts de utilitário
├── docker/            # Configurações Docker
├── docs/              # Documentação
├── AGENTS.md          # Instruções para agentes de desenvolvimento
├── MASTER_DEVELOPMENT_PLAN.md  # Plano mestre de desenvolvimento
├── PROJECT_STATUS.md  # Status atual do projeto
├── PROJECT_ARCHITECTURE.md     # Arquitetura detalhada
├── EXPERIMENT_REGISTRY.md      # Registro de experimentos
├── TEST_MATRIX.md              # Matriz de testes
├── DATA_DICTIONARY.md          # Dicionário de dados
├── RELEASE_NOTES.md            # Notas de release
└── README.md                   # Este arquivo
```

## Fases de Desenvolvimento

| Fase | Nome | Status |
|------|------|--------|
| P0 | Fundação | Planejado |
| P1 | Market Data Engine | Pendente |
| P2 | Historical Market Replay Engine | Pendente |
| P3 | Technical Analysis Engine | Pendente |
| P4 | Market Regime Engine | Pendente |
| P5 | Strategy Discovery Engine | Pendente |
| P6 | Especialização por Ação e Setor | Pendente |
| P7 | Backtesting Engine | Pendente |
| P8 | Validação Estatística | Pendente |
| P9 | Knowledge Engine | Pendente |
| P10 | Probability Engine | Pendente |
| P11 | Portfolio Optimization Engine | Pendente |
| P12 | Live Market Data Engine | Pendente |
| P13 | Live Market Intelligence Engine | Pendente |
| P14 | Stock Intelligence | Pendente |
| P15 | Paper Trading Engine | Pendente |
| P16 | Controle de Desempenho e Aprendizado Contínuo | Pendente |
| P17 | Desenvolvimento do Frontend | Pendente |
| P18 | Segurança e Governança | Pendente |
| P19 | Benchmark e Otimização | Pendente |

## Começando

### Pré-requisitos

- Python 3.11+
- Node.js 18+
- Docker e Docker Compose
- PostgreSQL 15+
- Redis 7+

### Instalação

```bash
# Clone o repositório
git clone <repository-url>
cd Luminor_Quant_Lab

# Configure o ambiente Python
python -m venv .venv
.\.venv\Scripts\Activate.ps1  # Windows
# ou
source .venv/bin/activate  # Linux/macOS

# Instale dependências
pip install -e .

# Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas configurações

# Inicie serviços de infraestrutura
docker-compose up -d postgres redis

# Execute os testes
pytest

# Inicie a API
uvicorn apps.api.main:app --reload

# Inicie o frontend (em outro terminal)
cd apps/dashboard
npm install
npm run dev
```

## Princípios Fundamentais

1. **Pesquisa histórica sem conhecimento do futuro** — Nenhum acesso a dados futuros durante simulações históricas.
2. **Descoberta automatizada** — A engine pesquisa novas combinações de indicadores e parâmetros.
3. **Validação estatística** — Estratégias devem demonstrar robustez fora da amostra.
4. **Especialização inteligente** — Estratégias em quatro níveis: global, setorial, individual, contextual.
5. **Aprendizado contínuo** — Estratégias monitoradas e reavaliadas quando perdem eficiência.
6. **Desempenho computacional** — CPU convencional, vetorização, paralelismo, otimização de memória.
7. **Separação entre pesquisa e operação** — Promoção de estratégias requer validação, versionamento e aprovação.

## Licença

Proprietário — Luminor Software.

## Contato

Luminor Software — Desenvolvimento de tecnologia quantitativa proprietária.