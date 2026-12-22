# DATA_COLLECTION_STATUS — Luminor QI

> Registro obrigatório de coleta/importação/validação/homologação (seção 20 do plano).
> Diferencia claramente **COLETADO / IMPORTADO / VALIDADO / HOMOLOGADO / BLOQUEADO**.
> Não apresenta estimativas como quantidades efetivamente coletadas.

## Estado atual (verificação inicial)

- Repositório: atualizado (em sync com `origin/main`), working tree clean.
- Baseline anterior reportado: 296 testes. **Estado atual verificado: 332 testes aprovados** (inclui a nova infraestrutura de coleta/banco/DQ).
- Arquivos históricos reais (COTAHIST_*.ZIP/TXT, CVM/DFP/ITR/FRE) **não encontrados** no disco (`C:\`, `D:\Projetos`, etc.).
- Fontes autoritativas identificadas (B3 COTAHIST, CVM `dados.cvm.gov.br`, BCB SGS/API, IBGE SIDRA), mas **coleta automatizada requer acesso/arquivo legítimo**; não foram realizadas downloads nem contornas de restrição.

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
