# AGENT_03_REPORT.md — Data Ingestion (em preparação)

## Escopo
- Adaptadores B3 COTAHIST, CVM DFP/ITR/FRE, SGS, SIDRA, eventos corporativos.
- CLI de importação, manifests, checksums, incremental, quarentena, Parquet.

## Estado
- Implementado: manifestos, SHA-256, CSV sintético determinístico, `importar_candles_sinteticos`, CLI `sintetico`.
- **COTAHIST parser corrigido (layout oficial 245 bytes)**: TIPREG/DATPRE/CODNEG/TPMERC/NOMRES/ESPECI/PREABE/PREMAX/PREMIN/PREMED/PREULT/PREOFC/PREOFV/TOTNEG/QUATOT/VOLTOT/PREEXE/INDOPC/DATVEN/FATCOT/PTOEXE/CODISI/DISMES com escalas decimais implícitas (4 casas), header (00)/detalhe (01)/trailer (99), contagem do trailer, quarentena OHLC, streaming ZIP/TXT (membros sem extensão).
- Testes COTAHIST: 15 (layout 245, header/trailer, contagem incorreta, truncado, OHLC inválido→quarentena, fator 1/100, ZIP múltiplos membros, streaming, manifesto SHA-256).

## Pendências
- Validação com arquivo COTAHIST oficial real obtido legitimamente (não automatizar downloads proibidos).
- Pipeline RAW→VALIDATED→NORMALIZED→CURATED, deduplicação, incremental, Parquet, PostgreSQL.
- CLI `cotahist --arquivo`, `validar --manifesto`, `status`, `exportar --formato parquet`.

## Pendências
- Estrutura `integrations/market_data_providers` e `integrations/economic_data`.
- Manifest de metadados, hashes e relatório de qualidade.
- Piloto 2015+ para ITUB4, BBAS3, PETR4, VALE3, WEGE3, MDIA3, TAEE4, SAPR4.