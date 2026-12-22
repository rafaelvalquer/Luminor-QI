# AGENT_03_REPORT.md — Data Ingestion (em preparação)

## Escopo
- Adaptadores B3 COTAHIST, CVM DFP/ITR/FRE, SGS, SIDRA, eventos corporativos.
- CLI de importação, manifests, checksums, incremental, quarentena, Parquet.

## Estado
- Implementado: manifestos, SHA-256, CSV sintético determinístico, `importar_candles_sinteticos`, CLI `sintetico`.
- Testes: 3 passando (determinismo, CSV, manifesto/hash).

## Pendências
- Download autorizado de COTAHIST/DFP/ITR/FRE/SGS/SIDRA.
- Adaptadores por provedor, incremental, quarentena, Parquet, PostgreSQL.

## Pendências
- Estrutura `integrations/market_data_providers` e `integrations/economic_data`.
- Manifest de metadados, hashes e relatório de qualidade.
- Piloto 2015+ para ITUB4, BBAS3, PETR4, VALE3, WEGE3, MDIA3, TAEE4, SAPR4.