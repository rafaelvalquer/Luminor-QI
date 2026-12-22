# PLANO MESTRE — Luminor QI (versão de trabalho)

> Plano de 19 fases (P0–P19) com prioridades e ciclos. Este arquivo é atualizado
> conforme o progresso verificável. Estados: PENDENTE | EM DESENVOLVIMENTO |
> IMPLEMENTADO | TESTADO | VALIDADO | HOMOLOGADO | BLOQUEADO.

## Visão
Plataforma quantitativa para pesquisa/descoberta/validação/armazenamento/monitoramento
de estratégias específicas por ativo, usando informações disponíveis em cada instante
histórico, sem look-ahead e sem dados sintéticos na base real.

## Fases
| Fase | Nome | Estado |
|------|------|--------|
| P0 | Fundação | TESTADO |
| P1 | Market Data Engine | TESTADO |
| P2 | Historical Market Replay Engine | TESTADO |
| P3 | Technical Analysis Engine | TESTADO |
| P4 | Backtesting & Strategy Discovery | TESTADO |
| P5 | Strategy Discovery Engine | TESTADO |
| P6 | Data Ingestion Engine | TESTADO |
| P6-Espec. | Especialização por Ação e Setor | IMPLEMENTADO (real: BLOQUEADO) |
| P7 | Backtesting Engine | TESTADO (consolidado em P4) |
| P8 | Validação Estatística | TESTADO |
| P9 | Knowledge Engine | TESTADO |
| P10 | Probability Engine | TESTADO |
| P11 | Portfolio Optimization Engine | TESTADO |
| P12 | Live Market Data Engine | TESTADO |
| P13 | Live Market Intelligence Engine | TESTADO |
| P14 | Stock Intelligence Engine | TESTADO |
| P15 | Paper Trading Engine | TESTADO |
| P16 | Aprendizado Contínuo | TESTADO |
| P17 | Frontend Completo | PENDENTE |
| P18 | Segurança e Governança | PENDENTE |
| P19 | Benchmark e Otimização | PENDENTE |

## Escopo atual (prioridade máxima): Real Market Data Collection & Historical Database
Ver `DATA_COLLECTION_STATUS.md` para o registro de coleta/importação/validação/
homologação/bloqueios.

Prioridades:
1. Verificar arquivos históricos locais e fontes autorizadas.
2. Coleta CVM/BCB/IBGE (automotriz, autorizada) e B3 COTAHIST (arquivo legítimo).
3. Homologar o primeiro arquivo COTAHIST real (Etapa A: 2025; B: 2015+; C: 2000–2014).
4. Data Quality, integridade PIT, eventos corporativos, fundamentais (CVM), macro (BCB/IBGE).
5. Primeiro experimento integrado com dados reais.

## Ciclos
- Ciclo 1: COTAHIST layout, Backtesting contabilidade, DSR/PBO, Probability Engine (concluído).
- Ciclo 2: homologação de Regime/Corporate Actions/Replay/Indicadores/Knowledge (concluído).
- Ciclo 3: P11 Portfolio, P6-Especialização, P12 Live Data, P13 Live Intel, P14 Stock Intel, P15 Paper Trading (concluído).
- Ciclo 4 (atual): coleta e banco histórico reais (esta sessão) — infraestrutura preparada;
  população real BLOQUEADA por ausência de fonte/arquivo legítimo.

## P16 — Aprendizado Contínuo (aceitação)

Objetivo: monitorar desempenho de estratégias/versões ao longo do tempo,
detectar deterioração com guardrails estatísticos e suportar rollback +
promoção/rejeição controlada (sem promoção automática).

Critérios:
- core/strategy_monitor implementado com: models, metrics, detection,
  health, decisions, runner.
- Promoção do Knowledge Engine atualiza versao_atual/ativa e registra
  aprovador/evidências; versao_recomendada não recai sobre versão
  não promovida.
- TradeLedger em ResultadoExecucao/CarteiraPaper para atribuição de
  performance por estratégia/versão.
- Detecção de deterioração: sharpe baixo, drawdown excedido, amostra
  insuficiente, PIT violation, stale data; histerese e mínimo de amostra.
- Avaliação de saúde: NORMAL/ATENCAO/DETERIORADA/INCOMPLETO com ação
  recomendada (nao_agir/notificar/reavaliar/rollback/prop_campeao).
- Decisões imutáveis: PromotionDecision e RollbackRecord com aprovador.
- 33 testes P16 passando; ruff/mypy limpos.
