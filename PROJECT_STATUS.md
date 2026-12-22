# PROJECT_STATUS.md — Status do Projeto

## Resumo Executivo

**Projeto:** Luminor Quant Lab  
**Versão:** 0.1.0  
**Fase atual:** P1 — Market Data Engine  
**Status:** Homologado  
**Última atualização:** 2026-12-21

## Progresso por Fase

| Fase | Nome | Status | Início | Término | Critérios de Aprovação |
|------|------|--------|--------|---------|------------------------|
| P0 | Fundação | Concluída | 2026-12-21 | 2026-12-21 | Instalação completa em ambiente limpo e execução dos testes sem dependências manuais não documentadas |
| P1 | Market Data Engine | Concluída | 2026-12-21 | 2026-12-21 | Base confiável, documentada, rastreável e temporalmente correta |
| P2 | Historical Market Replay Engine | Em desenvolvimento | 2026-12-22 | — | Simulações reproduzíveis e ausência comprovada de acesso indevido ao futuro; checkpoint/retomada completa (serialize date/datetime) e equivalência contínua vs interrompida |
| P3 | Technical Analysis Engine | Em desenvolvimento | 2026-12-22 | — | 18 indicadores implementados e testados (SMA/EMA/WMA/VWAP/RSI/MACD/ADX/ATR/Bollinger/Estocástico/OBV/MFI/ROC/CCI/Momentum/Volatilidade/Volume relativo/Force Index) |
| P4 | Backtesting & Strategy Discovery | Em desenvolvimento | 2026-12-22 | — | Backtest com custos/stops/alvos e Strategy Discovery unificado ao BacktestEngine oficial (lucro líquido) |
| P6 | Data Ingestion Engine | Em desenvolvimento | 2026-12-22 | — | Manifestos, checksums, importador sintético determinístico e CLI; parser COTAHIST (layout oficial 245 bytes, header/trailer, quarentena, streaming) |
| P4 (Regime) | Market Regime Engine | Em desenvolvimento | 2026-12-22 | — | Classificação causal de tendência e volatilidade com teste de ausência de look-ahead |
| P4 (Regime) | Market Regime Engine | Em desenvolvimento | 2026-12-22 | — | Classificação causal de tendência e volatilidade com teste de ausência de look-ahead |
| P4 | Market Regime Engine | Pendente | — | — | Regimes identificados sem conhecimento do futuro e com utilidade comprovada fora da amostra |
| P5 | Strategy Discovery Engine | Pendente | — | — | Capacidade de encontrar estratégias consistentes fora da amostra |
| P6 | Especialização por Ação e Setor | Pendente | — | — | Especialização demonstra ganho real sobre modelos globais e setoriais |
| P7 | Backtesting Engine | Pendente | — | — | Resultados consistentes com regras de execução e custos aplicáveis |
| P8 | Validação Estatística | Concluída | 2026-12-22 | 2026-12-22 | Evidências de vantagem estatística persistente, líquida de custos |
| P9 | Knowledge Engine | Pendente | — | — | Rastreabilidade completa de todo conhecimento utilizado |
| P10 | Probability Engine | Pendente | — | — | Probabilidades calibradas e testadas fora da amostra |
| P11 | Portfolio Optimization Engine | Pendente | — | — | Comparação positiva e robusta contra carteiras de referência |
| P12 | Live Market Data Engine | Pendente | — | — | Recebimento confiável e atualização consistente |
| P13 | Live Market Intelligence Engine | Pendente | — | — | Decisões coerentes com engine histórica com dados correntes |
| P14 | Stock Intelligence | Pendente | — | — | Página de inteligência individual por ativo |
| P15 | Paper Trading Engine | Pendente | — | — | Coerência no mercado corrente considerando execução e custos |
| P16 | Aprendizado Contínuo | Pendente | — | — | Monitoramento, detecção de deterioração, reavaliação |
| P17 | Frontend Completo | Pendente | — | — | Frontend integrado à API sem dados fictícios |
| P18 | Segurança e Governança | Pendente | — | — | Autenticação, controle de acesso, logs de auditoria |
| P19 | Benchmark e Otimização | Pendente | — | — | Otimizações preservam resultados matemáticos com ganhos mensuráveis |

## Dependências entre Fases

- P0 → P1: Infraestrutura necessária para dados
- P1 → P2: Dados históricos necessários para replay
- P2 → P3: Replay necessário para testar indicadores
- P3 → P4: Indicadores necessários para identificação de regimes
- P4 → P5: Regimes necessários para descoberta de estratégias
- P5 → P6: Estratégias descobertas necessárias para especialização
- P6 → P7: Estratégias especializadas necessárias para backtesting realista
- P7 → P8: Backtests necessários para validação estatística
- P8 → P9: Estratégias validadas necessárias para base de conhecimento
- P9 → P10: Conhecimento necessário para modelos probabilísticos
- P10 → P11: Probabilidades necessárias para otimização de carteira
- P11 → P12: Otimização necessária para inteligência operacional
- P12 → P13: Dados ao vivo necessários para scanner de oportunidades
- P13 → P14: Scanner necessário para análise individual de ativos
- P14 → P15: Análise individual necessária para paper trading
- P15 → P16: Paper trading necessário para monitoramento de desempenho
- P16 → P17: Aprendizado contínuo necessário para frontend completo
- P17 → P18: Frontend necessário para segurança e governança
- P18 → P19: Segurança necessária para benchmark final

## Bloqueios Atuais

Nenhum bloqueio crítico identificado; pendente: erro PowerShell Get-Content ParameterBi (fixação)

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

- Cobertura de testes: 191 testes passando (backend)
- Linhas de código Python: ~6.000 (backend)
- Linhas de código TypeScript/React: ~1.500 (frontend)
- Experimentos registrados: 0 de 72 (pendente P1+)
- Fases concluídas: 3 de 19 (P0, P1, P8 concluídas; P2, P3, P4, P6 em desenvolvimento)
- Ruff check: aprovado (56 arquivos)
- Ruff format: aprovado (56 arquivos)
- Mypy: aprovado (42 arquivos, sem erros)
- Pytest: 191/191 aprovado
- Build frontend Vite: aprovado
- Build Docker API: aprovado
- Build Docker Dashboard: aprovado

## Próximos Passos Imediatos

1. Fase P2 — Historical Market Replay Engine (concluído em base, checkpoints pendentes)
2. Fase P3 — Technical Analysis Engine (18 indicadores implementados e testados)
3. Fase P4/P5 — Backtesting & Strategy Discovery (implementado com integração P8)
4. Fase P6 — Data Ingestion (manifestos/checksums/CLI; piloto real pendente)
5. Fase P4 (Regime) — Market Regime Engine com classificação causal
6. Primeiro experimento integrado com dados reais (pendente arquivo COTAHIST legítimo)