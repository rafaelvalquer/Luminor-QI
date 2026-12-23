# TEST_MATRIX.md — Matriz de Testes

## Testes por Fase

### P0 — Fundação
- [ ] Teste de instalação do ambiente Python
- [ ] Teste de inicialização dos serviços Docker (PostgreSQL, Redis)
- [ ] Teste de leitura/gravação de variáveis de ambiente
- [ ] Teste de sistema de logs (estruturado, com rotação)
- [ ] Teste de configuração da aplicação
- [ ] Teste de execução dos testes pytest
- [ ] Teste de build do frontend (Vite)
- [ ] Teste de pipeline CI (GitHub Actions)

### P1 — Market Data Engine
- [x] Teste de cadastro de ativos (ordinárias, preferenciais, units, ETFs)
- [x] Teste de cadastro histórico de ativos (deslistadas, incorporadas, alteração de ticker)
- [x] Teste de ingestão de candles diários
- [x] Teste de ingestão de dados intradiários
- [x] Teste de point-in-time (não usar dados futuros)
- [x] Teste de point-in-time com data de disponibilização
- [x] Teste de eventos corporativos (dividendos, bonificações, desdobramentos, grupamentos, JCP)
- [x] Teste de integridade histórica (gaps, duplicidades, consistência)
- [x] Teste de data quality (valores nulos, outliers, consistência)
- [x] Teste de data quality com eventos corporativos (não falso positivo)
- [x] Teste de persistência de candles ajustados (preservando originais)
- [x] Teste de persistência de candles ajustados (preservando originais)
- [x] Teste de consistência OHLC completo (abertura/máxima/mínima/fechamento) para desdobramento, grupamento e dividendo
- [x] Teste de integridade do volume financeiro após ajuste
- [x] Teste de `ajustar_candle` com múltiplos eventos acumulados e preservação do original
- [x] Teste de dividendos consecutivos e desdobramento seguido de grupamento
- [x] Teste de eventos futuros bloqueados e eventos sem procedência temporal (STRICT)
- [x] Teste de idempotência (duplicidade de evento) e fatores inválidos
- [x] **COTAHIST layout oficial 245 bytes**: header (00)/detalhe (01)/trailer (99), contagem do trailer, quarentena OHLC, truncado, ZIP (múltiplos membros/sem extensão), streaming, manifesto SHA-256

### P4/P5/P6 — Backtest, Discovery e Ingestion
- [x] Teste de backtest com compra/venda, stops/alvos e custos
- [x] Teste de Strategy Discovery com Optuna (SMA cross-over)
- [x] Teste de importação sintética com determinismo e SHA-256
- [x] Teste de manifesto e exportação CSV
- [x] Teste de classificação causal de tendência/alta e baixa
- [x] Teste de volatilidade alta e ausência de look-ahead no primeiro candle
- [x] **Retomada do Replay Engine**: equivalência execução contínua vs interrompida/persistida/restaurada (decisões, candles, ordem)
- [x] **Backtesting/Strategy Discovery**: Optuna integrado ao BacktestEngine oficial (lucro líquido com custos/slippage)

### V5 — Laboratório Quantitativo Operacional (NSGA-II + Homologação + Persistência)
- [x] Teste de loader OHLC real (parquet/CSV) com hash determinístico de dataset
- [x] Teste de avaliacao padronizada via MotorExecucao (metricas liquidas, retornos diarios, reconciliacao)
- [x] Teste de Genoma estrutural (familia, indicadores, regras, filtros, parametros)
- [x] Teste de invalidacao de fitness apos mutacao/cruzamento/especializacao
- [x] Teste de NSGA-II completo: sort_nao_dominado, distancia_crowding, selecionar_nsga2, pesquisa_nsga2
- [x] Teste de fronteira de Pareto e dominancia multi-objetivo
- [x] Teste de walk-forward sem look-ahead bias (separacao rigorosa treino/validacao/teste)
- [x] Teste de teste final intocado (dados nunca vistos na evolucao)
- [x] Teste de penalidade de complexidade estrutural real
- [x] Teste de homologação científica: DSR (Deflated Sharpe Ratio)
- [x] Teste de homologação científica: PBO via CSCV (Probabilidade de Backtest Overfitting)
- [x] Teste de homologação científica: Correcao de multiplos testes (Holm)
- [x] Teste de benchmark financeiro paralelo com cache por-processo (ProcessPoolExecutor)
- [x] Teste de persistencia concorrente SQLite (WAL, UNIQUE, BEGIN IMMEDIATE + retry)
- [x] Teste de checkpoints atomicos por etapa (GERAR, TESTAR, OTIMIZAR, VALIDAR, CLASSIFICAR, REGISTRAR, EVOLUIR)
- [x] Teste de registro de candidatos negativos (rejeitados) auditaveis
- [x] Teste de bateria multi-ativo B3 (ITUB4, BBAS3, PETR4, VALE3, WEGE3) com ranking e evidencia OOS
- [x] Teste de referencia Buy & Hold no teste final intocado
- [x] Teste de robustez: excecao em avaliacao nao derruba geracao (fitness = -inf)

### P2 — Historical Market Replay Engine
- [x] Teste de relógio simulado
- [x] Teste de controle de acesso temporal (bloqueio de dados futuros)
- [x] Teste de snapshots
- [x] Teste de reprodução determinística (mesma seed = mesmo resultado)
- [x] Teste de execução incremental
- [x] Teste de retomada de simulações
- [x] Teste de detecção de look-ahead bias
- [x] Teste de cenários adversos (tentativa de vazamento de futuro)

### P3 — Technical Analysis Engine
- [x] Teste de SMA, EMA, WMA, VWAP
- [x] Teste de RSI, MACD, ADX, ATR
- [x] Teste de Bollinger Bands, Estocástico, OBV, MFI
- [x] Teste de ROC, CCI, Momentum
- [x] Teste de volatilidade histórica, retornos acumulados, desvio padrão
- [x] Teste de volume relativo, força relativa
- [ ] Teste de equivalência com implementações de referência (TA-Lib, pandas-ta)
- [ ] Teste de vetorização e performance

### P4 — Market Regime Engine
- [x] Teste de identificação de regimes (alta, baixa, lateral, volatilidade alta/baixa, transição, estresse, recuperação)
- [x] Teste de transições entre regimes
- [x] Teste de robustez da classificação
- [x] Teste sem look-ahead bias

### P5 — Strategy Discovery Engine
- [ ] Teste de busca combinatória de indicadores
- [x] Teste de algoritmos evolutivos (mutação, cruzamento)
- [x] Teste de otimização bayesiana (Optuna)
- [ ] Teste de busca progressiva (eliminação)
- [ ] Teste de ensemble
- [ ] Teste de validação estrutural de estratégias
- [x] Teste de estratégias causais (sma/ema cross, rsi, momentum, reversao, breakout, bollinger, adx, macd, combinada; sem look-ahead)
- [x] Teste de bateria de estratégias via MotorExecucao (único caminho de execução financeira)

### P6 — Especialização por Ação e Setor
- [ ] Teste de estratégias globais
- [ ] Teste de estratégias setoriais
- [ ] Teste de estratégias individuais
- [ ] Teste de estratégias contextuais (ação + regime)
- [ ] Teste de proteções (mínimo de observações, regularização, modelos hierárquicos)

### P7 — Backtesting Engine
- [x] Teste de ordens de compra e venda
- [x] Teste de ordens limitadas e a mercado
- [x] Teste de stops e take profit
- [x] Teste de execução parcial
- [x] Teste de slippage e spread
- [x] Teste de corretagem e emolumentos
- [x] Teste de dividendos e eventos corporativos
- [x] Teste de gestão de caixa
- [x] Teste de métricas (retorno, CAGR, Sharpe, Sortino, Calmar, MDD, Profit Factor, etc.)
- [x] Teste de reconciliação financeira

### P8 — Validação Estatística
- [x] Teste de Walk-Forward Analysis
- [x] Teste de Out-of-Sample
- [x] Teste de Purged Cross-Validation
- [x] Teste de embargo temporal
- [x] Teste de Deflated Sharpe Ratio
- [x] Teste de Probability of Backtest Overfitting (PBO)
- [x] Teste de Bootstrap por blocos
- [x] Teste de Monte Carlo
- [x] Teste de correção de múltiplos testes (Bonferroni/Holm)
- [x] Teste de análise de sensibilidade (one-at-a-time)
- [x] Teste de integração walk-forward + backtest (Optuna + BacktestEngine)
- [x] Teste de integração purged CV + backtest

### P9 — Knowledge Engine
- [x] Teste de registro de estratégias (identificação, versão, parâmetros, regras)
- [x] Teste de base de conhecimento
- [x] Teste de versionamento de estratégias
- [x] Teste de rastreabilidade completa

### P10 — Probability Engine
- [x] Teste de probabilidade de valorização/desvalorização
- [x] Teste de retorno esperado, mediana, quantis
- [x] Teste de probabilidade de atingir alvo e stop (primeira passagem, soma=1, ICs)
- [x] Teste de regressão logística e modelos de classificação (validação de NaN/Inf, labels, classes, normalização no treino, falha se não treinado)
- [x] Teste de calibração probabilística (Brier Score, Log Loss, Brier Skill, ECE via decomposição)
- [x] Teste fora da amostra

### P11 — Portfolio Optimization Engine
- [ ] Teste de alocação Equal Weight
- [ ] Teste de Minimum Variance
- [ ] Teste de Mean-Variance
- [ ] Teste de Risk Parity
- [ ] Teste de simulação de capital (ex: R$ 1.000)
- [ ] Teste de correlação e diversificação
- [ ] Teste de rebalanceamento

### P12 — Live Market Data Engine
- [ ] Teste de conexão com provedores
- [ ] Teste de recepção de cotações
- [ ] Teste de atualização de candles
- [ ] Teste de atualização de indicadores
- [ ] Teste de controle de atrasos
- [ ] Teste de reconexão automática
- [ ] Teste de validação de dados
- [ ] Teste de controle de duplicações
- [ ] Teste de histórico intradiário
- [ ] Teste de monitoramento de integridade

### P13 — Live Market Intelligence Engine
- [ ] Teste de stock scanner (universo elegível da B3)
- [ ] Teste de opportunity ranking
- [ ] Teste de classificações (compra, venda, manter, evitar, etc.)
- [ ] Teste de horizontes (intraday, curto, médio, longo prazo)
- [ ] Teste de alertas
- [ ] Teste de latência do scanner

### P14 — Stock Intelligence
- [ ] Teste de página individual de ativo
- [ ] Teste de explicabilidade (por que selecionou, qual estratégia, fatores de risco)
- [ ] Teste de comparação setorial

### P15 — Paper Trading Engine
- [x] Teste de capital virtual
- [x] Teste de compra e venda simuladas
- [x] Teste de ordens, stops, alvos
- [x] Teste de custos e slippage
- [x] Teste de posições e resultados
- [x] Teste de comparação com backtests
- [ ] Teste de champion-challenger

### P16 — Aprendizado Contínuo
- [x] Teste de monitoramento de estratégias
- [x] Teste de detecção de deterioração
- [x] Teste de rollback e histórico de versões
- [x] Teste de reavaliação e promoção/rejeição

### P17 — Frontend
- [x] Teste de dashboard principal
- [x] Teste de market overview
- [x] Teste de opportunity ranking
- [x] Teste de stock analysis
- [x] Teste de strategy explorer
- [x] Teste de portfolio manager
- [x] Teste de investment simulator
- [x] Teste de alert center
- [x] Teste de data status
- [x] Teste de integração com API (sem dados fictícios)

### P18 — Segurança e Governança
- [ ] Teste de autenticação
- [ ] Teste de controle de acesso
- [ ] Teste de proteção de credenciais
- [ ] Teste de logs de auditoria
- [ ] Teste de backups e recuperação
- [ ] Teste de isolamento de pesquisa e produção

### P19 — Benchmark e Otimização
- [ ] Teste de estratégias testadas por segundo
- [ ] Teste de pregões processados por segundo
- [ ] Teste de ativos analisados por segundo
- [ ] Teste de tempo de backtest
- [ ] Teste de consumo de RAM e CPU
- [x] Teste de escalabilidade
- [ ] Teste de latência do scanner

## Tipos de Teste

| Tipo | Descrição | Ferramenta |
|------|-----------|------------|
| Unitário | Teste de funções individuais | pytest |
| Integração | Teste de integração entre módulos | pytest |
| Regressão | Teste de não regressão | pytest |
| Performance | Teste de desempenho | pytest-benchmark |
| Estatístico | Teste de validação estatística | pytest, SciPy |
| E2E | Teste end-to-end | pytest, Playwright (frontend) |

## Critérios de Aprovação

- Todos os testes unitários devem passar.
- Cobertura mínima de 80% para código de core/.
- Testes de look-ahead bias devem falhar se houver vazamento de futuro.
- Testes de performance devem estabelecer baseline e não regressar.
- Testes estatísticos devem validar significância (p < 0.05).