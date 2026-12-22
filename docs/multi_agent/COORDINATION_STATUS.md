# COORDINATION_STATUS.md — Status de Coordenação Multi-Agente

## Visão Geral

- Coordenador (Agente 0): este agente.
- Agentes 1–5: preparados por branch/worktree; execução isolada quando possível.
- Integração: somente após auditoria e testes.

## Branches

| Agente | Branch | Status |
|--------|--------|--------|
| Coordenador | main | ativa |
| A1 | feature/p1-hardening | preparada |
| A2 | feature/p2-replay | preparada |
| A3 | feature/data-ingestion | preparada |
| A4 | feature/p3-technical | preparada |
| A5 | feature/p4-regime | preparada |

## Estado Atual (baseline)

- P1: `ajustar_candle` finalizado; sequências A→B→A, ativos diferentes e persistência de candle ajustado; 133 testes totais.
- P2: ReplayEngine com clock/snapshots/bloqueio; 7 testes.
- P3: 18 indicadores; 18 testes.
- P4/P5: BacktestEngine + Strategy Discovery Optuna; 3 testes.
- P6: Data Ingestion (manifestos/SHA-256/CLI sintético); 3 testes.
- P4 (Regime): classificação causal; 5 testes.
- Total: 133 testes passando; mypy core/integrations 46 arquivos OK; ruff OK.

## Dependências

- P1 → P2 → P3 → P4 → P5.
- Data Ingestion (A3) é pré-requisito para validação com dados reais.
- Market Regime (A5) depende de indicadores (P3).

## Próximos Ciclos

1. Auditoria independente de P1/P2/P3/P4.
2. Iniciar Data Ingestion (A3) com CLI/manifests.
3. Iniciar Market Regime (A5) com dados sintéticos.
4. Ampliar testes adversarial de look-ahead no P2.
5. Atualizar documents centrais apenas no coordenador.