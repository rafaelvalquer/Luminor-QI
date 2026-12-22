# INTEGRATION_PLAN.md — Plano de Integração Multi-Agente

## Ordem
1. Contratos compartilhados (pronto).
2. Auditoria P1/P2/P3/P4.
3. A3 Data Ingestion (paralelo, sem depender de merge).
4. A5 Market Regime (sintético).
5. Testes integrados P1–P5.
6. Auditoria final e merge autorizado para main.

## Regra
- Nenhum merge direto para main por agentes.
- Coordenador revisa e faz merge a partir de `integration/multi-agent`.
- Preservar branches e histórico.

## Critérios de aprovação
- Pytest, Ruff, format, Mypy.
- Testes adversariais de look-ahead.
- Auditoria matemática de indicadores/custos.
- Reprodutibilidade por seed.