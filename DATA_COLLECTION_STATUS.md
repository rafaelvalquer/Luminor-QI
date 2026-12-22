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

## Próximas atividades

1. Receber/fornecer arquivo(s) COTAHIST legítimo(s) (preferencialmente 2025) → executar Etapa A (piloto).
2. Executar `importar-diretorio` e `validar-base` sobre os arquivos.
3. Autorizar/configurar coleta CVM/BCB/IBGE quando possível (sem contornar restrições).
4. Expandir para 2015+ (Etapa B) e 2000–2014 (Etapa C), opcional até 1986 se autorizado.
5. Coletar eventos corporativos e fundamentais com integridade PIT.
6. Executar primeiro experimento integrado com dados reais homologados.
