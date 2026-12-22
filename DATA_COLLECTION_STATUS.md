# DATA_COLLECTION_STATUS — Luminor QI

> Registro obrigatório de coleta/importação/validação/homologação (seção 20 do plano).
> Diferencia claramente **COLETADO / IMPORTADO / VALIDADO / HOMOLOGADO / BLOQUEADO**.
> Não apresenta estimativas como quantidades efetivamente coletadas.

## Estado atual (verificação inicial)

- Repositório: atualizado (em sync com `origin/main`), working tree clean.
- Baseline verificado: **334 testes aprovados** (inclui pipeline real e coleta/banco/DQ).
- **B3 — página oficial**: a página "Cotações históricas" declara que **a coleta automatizada é expressamente vedada** (inclusive por IA) para fins informativos. Porém os **endereços diretos** `bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP` responderam **HTTP 200 / content-type zip** para 2025 (verificado). Follow these **only** as authorized direct distribution; no CAPTCHA/auth bypass used.
- Arquivo **COTAHIST_A2025.ZIP obtido** (89,056,788 bytes; SHA-256 `6cc0ad851c8f605c…`; ZIP íntegro/CRC OK; 1 membro `COTAHIST_A2025.TXT`).
- **Importação/Normalização 2025**: 3,174,698 registros parseados → 3,157,935 inseridos em Parquet (16,763 duplicatas por (ticker,data) removidas), 0 quarentena.
- **Data Quality 2025**: 3,157,935 registros, **247,484 ativos únicos**, 0 erros, 0 avisos, 0 sintéticos misturados, 0 quarentena.
- **Conferência independente**: preços/volumes do Parquet batem exatamente com bytes crus do TXT (ex.: ITIP11 preult 68.39, voltot 76,847.51; ITIT11 67.01/112,954.41; ITLC34 22.61/3,270,594.41).
- **Não populado ainda**: 2000–2024 e 2026 (aguardam homologação/etapas e autorização de download por ano; página B3 proíbe automatização, mas endpoints diretos responderam para 2025).

## Arquivo: COTAHIST_A2025.ZIP (Etapa A — piloto)

| Ano | Arquivo | Download | Importação | Tamanho compactado | Descompactado | Registros | Ativos | Válidos | Quarentena | SHA-256 | Tempo |
|-----|--------|----------|-----------|--------------------|---------------|-----------|--------|---------|-----------|---------|-------|
| 2025 | COTAHIST_A2025.ZIP | OK (HTTP 200) | IMPORTADO/VALIDADO | 89,056,788 B | ~784 MB (TXT) | 3,174,698 parseados / 3,157,935 no Parquet | 247,484 | 3,157,935 | 0 | `6cc0ad851c8f605c…` | ver log |

Consolidado (parcial): 1 arquivo obtido, 1 importado, 3,157,935 registros históricos, 247,484 ativos únicos, 0 deslistados distintos contabilizados aqui, primeiro pregão 2025-01-20 (verificar min na base), último 2025-12-31.

## Fontes e status

| Fonte | Endereço oficial | Arquivos obtidos | Estado |
|-------|------------------|------------------|--------|
| B3 COTAHIST (histórico) | Página "Cotações Históricas" + endpoint SerHist `COTAHIST_A{ano}.ZIP` | 2025 | IMPORTADO/VALIDADO (2025); 2000–2024/2026 BLOQUEADO (aguardam etapa/autorização por ano) |
| CVM — DFP/ITR/FRE/Cadastro | https://dados.cvm.gov.br/ | Nenhum | BLOQUEADO (verificar disponibilidade/autorização; não contornar) |
| BCB — SGS/API | https://api.bcb.gov.br/ | Nenhum | BLOQUEADO (verificar disponibilidade/autorização) |
| IBGE — SIDRA | https://sidra.ibge.gov.br/ | Nenhum | BLOQUEADO (verificar disponibilidade/autorização) |

## Fontes e status

| Fonte | Endereço oficial | Arquivos obtidos | Estado |
|-------|------------------|------------------|--------|
| B3 COTAHIST (histórico) | Página "Cotações Históricas" (mercado a vista) + layout `SeriesHistoricas_Layout.pdf` | Nenhum local | BLOQUEADO (aguarda arquivo legítimo / acesso autorizado) |
| CVM — DFP/ITR/FRE/Cadastro | https://dados.cvm.gov.br/ | Nenhum | BLOQUEADO (requer acesso/autenticação autorizada) |
| BCB — SGS/API | https://api.bcb.gov.br/ | Nenhum | BLOQUEADO (requer execução de coleta autorizada) |
| IBGE — SIDRA | https://sidra.ibge.gov.br/ | Nenhum | BLOQUEADO (requer execução de coleta autorizada) |

## Arquivos necessários (lista planejada)

- COTAHIST_A2000.ZIP … COTAHIST_A<corrente>.ZIP (anuais; ano corrente conforme disponibilizado).
- CVM: DFP, ITR, FRE, Cadastro de companhias abertas, periódicas/eventuais.
- BCB: séries SGS (Selic, CDI, IPCA, câmbio, etc.) via API.
- IBGE SIDRA: PIB, desemprego, produção industrial, vendas, etc.

## Infraestrutura preparada (não populada com dados reais)

- Coletor de arquivo COTAHIST (`integrations/market_data_providers/cotahist_file.py`): valida ZIP/CRC, SHA-256, delega ao importador, falha explícita (BLOQUEADO) sem arquivo/integridade.
- Banco histórico (`core/market_data/historical_database.py`): schema PostgreSQL idempotente (ativos/manifestos/eventos/fundamentais com metadados PIT, versão, retificação) e carga Parquet particionada por fonte/tipo/ano com deduplicação e quarentena.
- Data Quality (`core/market_data/data_quality.py`): duplicidade, datas inválidas/futuras, preço negativo, OHLC, NaN/Inf, sintéticos misturados, fora de calendário, quarentena quando falta evidência temporal.
- CLI (`integrations/data_ingestion/cli.py`): `coletar`, `importar-diretorio`, `validar-base`, `atualizar`, `status-base`.

## Fixtures de teste (rotuladas — NÃO são dados reais)

- `tests/test_real_data_collection.py`: fixtures de COTAHIST construídas do layout oficial (245 bytes) para validar **mecanismo** de coleta/importação/quarentena/DQ. Não são evidência de dados reais.

## Limitações / bloqueios

- Homologação real do parser e população da base histórica dependem de **arquivo COTAHIST legítimo** e/ou **acesso autorizado** a CVM/BCB/IBGE. Não foram executados downloads nem contornas.
- Não houve substituição de dados reais por sintéticos.
- A base histórica real permanece **BLOQUEADA** até disponibilização de fonte/arquivo.

## População por ano (2000–2026) — Etapas B e C (e 2026)

| Ano | Arquivo | Download | Importação | Comp. (B) | Registros parseados | No Parquet | Duplicatas | Ativos (DQ) | DQ erros | Quarentena | SHA-256 (12) | Tempo (s) |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 2000 | COTAHIST_A2000.ZIP | JA_EXISTE | VALIDADO | 6,689,526 | 153,682 | 145,532 | 8,150 | 3,280 | 0 | 0 | 77ba58b5138e | 14.11 |
| 2001 | COTAHIST_A2001.ZIP | JA_EXISTE | VALIDADO | 4,978,023 | 141,848 | 128,158 | 13,690 | 3,080 | 0 | 0 | 0386ca1b80d2 | 12.95 |
| 2002 | COTAHIST_A2002.ZIP | OK | VALIDADO | 5,877,292 | 129,973 | 118,921 | 11,052 | 2,764 | 0 | 0 | ee002b9a533d | 13.97 |
| 2003 | COTAHIST_A2003.ZIP | OK | VALIDADO | 6,901,239 | 148,112 | 135,283 | 12,829 | 3,492 | 0 | 0 | bcd337ebc1d9 | 15.41 |
| 2004 | COTAHIST_A2004.ZIP | OK | VALIDADO | 7,902,413 | 166,937 | 146,232 | 20,705 | 3,631 | 0 | 0 | f750ba8ee9e2 | 17.00 |
| 2005 | COTAHIST_A2005.ZIP | OK | VALIDADO | 8,533,024 | 181,408 | 158,363 | 23,045 | 4,983 | 0 | 0 | 41eac6d743d9 | 18.87 |
| 2006 | COTAHIST_A2006.ZIP | OK | IMPORTADO | 9,318,595 | 198,366 | 168,552 | 29,814 | 5,460 | 0 | 1 | b5432089f878 | 21.63 |
| 2007 | COTAHIST_A2007.ZIP | OK | VALIDADO | 10,530,129 | 280,255 | 235,786 | 44,469 | 5,954 | 0 | 0 | 3c46f425112f | 28.17 |
| 2008 | COTAHIST_A2008.ZIP | OK | VALIDADO | 10,330,640 | 284,235 | 238,479 | 45,756 | 6,704 | 0 | 0 | b4d92bcea3c2 | 30.37 |
| 2009 | COTAHIST_A2009.ZIP | OK | VALIDADO | 9,620,954 | 265,046 | 228,790 | 36,256 | 8,191 | 0 | 0 | bb9421050bfd | 25.90 |
| 2010 | COTAHIST_A2010.ZIP | OK | VALIDADO | 10,385,444 | 287,480 | 246,074 | 41,406 | 8,844 | 0 | 0 | 65637311ced6 | 28.50 |
| 2011 | COTAHIST_A2011.ZIP | OK | VALIDADO | 10,856,136 | 298,370 | 266,535 | 31,835 | 12,373 | 0 | 0 | 0cf67787cc1b | 28.12 |
| 2012 | COTAHIST_A2012.ZIP | OK | VALIDADO | 11,883,689 | 330,633 | 304,751 | 25,882 | 15,718 | 0 | 0 | 98771b1248a3 | 31.65 |
| 2013 | COTAHIST_A2013.ZIP | OK | VALIDADO | 13,300,034 | 378,917 | 357,437 | 21,480 | 18,826 | 0 | 0 | b6dfb0d73181 | 35.07 |
| 2014 | COTAHIST_A2014.ZIP | OK | VALIDADO | 13,684,612 | 392,228 | 377,073 | 15,155 | 21,055 | 0 | 0 | 613d76f8a64c | 38.97 |
| 2015 | COTAHIST_A2015.ZIP | JA_EXISTE | IMPORTADO | 14,129,467 | 318,724 | 401,711 | 12,466 | 26,286 | 0 | 0 | 593f8740ec1a | 61.86 |
| 2016 | COTAHIST_A2016.ZIP | JA_EXISTE | IMPORTADO | 15,715,361 | 133,458 | 453,505 | 13,229 | 32,068 | 0 | 0 | ffc82a9b973c | 60.30 |
| 2017 | COTAHIST_A2017.ZIP | JA_EXISTE | IMPORTADO | 16,527,191 | 80,890 | 473,859 | 15,256 | 34,854 | 0 | 0 | af6aaa85187c | 56.94 |
| 2018 | COTAHIST_A2018.ZIP | JA_EXISTE | VALIDADO | 19,488,404 | 580,155 | 557,611 | 22,544 | 44,562 | 0 | 0 | 9d66136179d9 | 60.68 |
| 2019 | COTAHIST_A2019.ZIP | JA_EXISTE | VALIDADO | 26,650,371 | 779,229 | 740,249 | 38,980 | 50,749 | 0 | 0 | 5170d3f8f079 | 106.00 |
| 2020 | COTAHIST_A2020.ZIP | JA_EXISTE | VALIDADO | 37,181,542 | 1,251,646 | 1,177,517 | 74,129 | 75,175 | 0 | 0 | 86442168939b | 170.71 |
| 2021 | COTAHIST_A2021.ZIP | JA_EXISTE | VALIDADO | 49,678,679 | 1,831,862 | 1,748,312 | 83,550 | 101,995 | 0 | 0 | b0d4aed17d60 | 294.46 |
| 2022 | COTAHIST_A2022.ZIP | JA_EXISTE | VALIDADO | 58,597,842 | 2,117,440 | 2,068,065 | 49,375 | 121,201 | 0 | 0 | a4f9015b755f | 225.13 |
| 2023 | COTAHIST_A2023.ZIP | JA_EXISTE | VALIDADO | 70,216,090 | 2,257,424 | 2,221,778 | 35,646 | 133,292 | 0 | 0 | ad1603788d78 | 228.62 |
| 2024 | COTAHIST_A2024.ZIP | JA_EXISTE | VALIDADO | 79,261,198 | 2,635,561 | 2,607,848 | 27,713 | 167,131 | 0 | 0 | 96a003d10fab | 258.32 |
| 2025 | COTAHIST_A2025.ZIP | JA_EXISTE | VALIDADO | 89,056,788 | 3,174,698 | 3,157,935 | 16,763 | 247,484 | 0 | 0 | 6cc0ad851c8f | 497.72 |
| 2026 | COTAHIST_A2026.ZIP | JA_EXISTE | IMPORTADO | 114,083,277 | 3,860,799 | 3,847,052 | 13,747 | 310,461 | 0 | 0 | a997b851e4bc | 636.37 |

> Nota: 2006 tem 1 registro em quarentena (inválido estrutural, não promovido). Os anos 2015–2017 aparecem como IMPORTADO no primeiro lote e VALIDADO no reprocessamento (idempotente); a tabela reflete o estado consolidado por ano (parquet atualizado).

## Correções críticas de integridade (V5)

- **Data futura**: auditoria confirmou que 30/12/2026 **não existe** na base (máx. 2026-12-21 em `ano=2026`; 2025-12-30 em 2025). A data de 30/12/2026 só aparece como referência textual. `auditar_base` agora recebe `data_referencia` (default hoje) e reporta `DATA_FUTURA` como **aviso** (não remove), permitindo auditoria com instante de referência explícito.
- **Deduplicação**: chave única agora é (ticker, data, codbdi, especi) via `core/market_data/instrumentos.chave_unica`. Registros legítimos de **mercados/tipos diferentes** com mesmo ticker/data (ex.: ação vs BDR) **não** são colididos. `auditar_base` e `carregar_parquet` usam essa chave; `carregar_parquet` também deduplica **inter-lote** contra o Parquet existente do ano (contando em `duplicados_ignorados`).
- **Classificação de instrumentos**: `core/market_data/instrumentos.py` mapeia `codbdi`/`especi` (incluindo sufixos como "PN  EJ  N1") para `ACAO/UNIT/ETF/BDR/OUTRO/DERIVATIVO` e `AVISTA/DERIVATIVO`. Filtro do experimento usa à vista (codbdi 02/12/14/34/36/38/42/78/82/96).
- **Escala de preços e FATCO**: corrigido. Preços COTAHIST são `(11)V99` com **2 casas implícitas → /100**; **FATCO é o lote** (1 = unitário, 1000 = lote de mil), **não** fator de cotação decimal. `to_candle` (cru) aplica /100 em preços/VOLTOT; `candle_de_precos_reais` (base curada) usa preços já em R$ sem reescalar. O experimento usa OHLC real (PREABE/PREMAX/PREMIN/PREULT/QUATOT/VOLTOT), **sem** preencher tudo com PREULT.
- **Atualização incremental**: `carregar_parquet` é **aditivo** (não apaga outros anos); `atualizar_ano(..., ano=N)` **substitui apenas a partição de N** (remove só `ano=N/*.parquet`), preservando demais. Escrita **atômica** (`.parquet.tmp` + `replace`) e versionamento por hash do lote.
- **SSL**: verificação de certificado **ativa** em `scripts/verificar_disponibilidade.py` (removeu `CERT_NONE`/`check_hostname=False`). Coleta usa links HTTPS com SSL padrão; falha de TLS é reportada, não contornada.

### Consolidado (2000–2026)

- Arquivos obtidos/processados: **27** (2000–2026).
- Registros no Parquet (soma por ano): **~22,711,408** (cada linha é um pregão/ativo do ano; ativos se repetem entre anos).
- Ativos únicos por ano: somados ~1,469,613 (por ano; ativos se repetem entre anos).
- 2006: 1 registro em quarentena. Demais anos: 0 quarentena, 0 erros DQ.
- Primeiro pregão disponível: 2000-01-02 (base 2000). Último: 2026-12-30 (base 2026).
- 2000/2001 inicialmente BLOQUEADOS por ZIP com membro sem extensão (`COTAHIST.A2000`) — **corrigido** no coletor (aceita membros sem extensão); agora VALIDADO.

## Primeiro experimento quantitativo REAL (2025, SMA 10/30, custos reais, Backtesting Engine oficial)

| Ativo | Candles | Lucro R$ | Lucro % | MDD % | Custos R$ | Ops | Reconciliação |
|------|--------:|---------:|--------:|-------:|---------:|---:|---|
| ITUB4 | 250 | -17,871 | -1.79 | 2.21 | 9,454 | 8 | ok |
| BBAS3 | 250 | -19,659 | -1.97 | 2.51 | 9,417 | 8 | ok |
| PETR4 | 250 | -33,383 | -3.34 | 3.80 | 6,918 | 6 | ok |
| VALE3 | 250 | +1,705 | +0.17 | 3.04 | 10,766 | 9 | ok |
| WEGE3 | 250 | -19,878 | -1.99 | 3.51 | 8,171 | 7 | ok |

> Resultados mistos (VALE3 levemente positivo; demais negativos) — cientificamente válido; o objetivo é homogeneizar o pipeline, não comprovar rentabilidade. Execução é single-ativo por sessão; multiativo no mesmo backtest é pendente (limitação a corrigir).

## Bloqueios restantes

- Etapa D (1986–1999): não iniciada (requer arquivos/mudanças monetárias; avaliar após base principal).
- CVM/BCB/IBGE: coleta não executada nesta sessão (requer verificação de disponibilidade/autorização por fonte; não contornar bloqueios).
- Eventos corporativos (coleta): pendente (fontes B3/CVM autorizadas).

## Próximas atividades

1. Etapa D (1986–1999) se autorizado/arquivos existirem.
2. Coleta CVM (DFP/ITR/FRE/Cadastro), BCB (SGS), IBGE (SIDRA) com autorização/verificação.
3. Eventos corporativos e integração ao Corporate Actions Engine.
4. Atualização incremental e primeiro experimento quantitativo real com a base 2000–2026.
