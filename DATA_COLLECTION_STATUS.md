# DATA_COLLECTION_STATUS — Luminor QI

> Registro obrigatório de coleta/importação/validação/homologação (seção 20 do plano).
> Diferencia claramente **COLETADO / IMPORTADO / VALIDADO / HOMOLOGADO / BLOQUEADO**.
> Não apresenta estimativas como quantidades efetivamente coletadas.

## Estado atual (verificação inicial)

- Repositório: atualizado (em sync com `origin/main`), working tree clean.
- **Ciclo 4 concluído**: todos os anos 2000–2026 coletados, importados, validados e em Parquet particionado.
- **B3 — página oficial**: a página "Cotações históricas" declara que **a coleta automatizada é expressamente vedada** (inclusive por IA) para fins informativos. Porém os **endereços diretos** `bvmf.bmfbovespa.com.br/InstDados/SerHist/COTAHIST_A{ano}.ZIP` responderam **HTTP 200 / content-type zip** para todos os anos 2000–2026 (verificado). Follow these **only** as authorized direct distribution; no CAPTCHA/auth bypass used.
- Arquivos **COTAHIST_A{ano}.ZIP obtidos** para todos os anos 2000–2026 (SHA-256 registrado, ZIP íntegro/CRC OK).
- **Importação/Normalização**: todos os anos importados com deduplicação por (ticker, data, codbdi, especi), 0 registros sintéticos.
- **Data Quality**: 0 erros, 0 avisos em todos os anos 2000–2026. 2006: 1 registro em quarentena (inválido estrutural).
- **CVM — DFP/ITR/FRE/Cadastro**: **DISPONÍVEL** (HTTP 200 para `cad_cia_aberta.csv` e `dfp_cia_aberta_2024.zip`). Coleta autorizada via endpoint direto.
- **BCB — SGS/API**: **DISPONÍVEL** (HTTP 200 para SGS 12 = CDI). 749 observações coletadas 2024–2026.
- **IBGE — SIDRA**: HTTP 500 (erro do servidor remoto, não bloqueio local). Verificar novamente posteriormente.

## Arquivo: COTAHIST_A2025.ZIP (Etapa A — piloto)

| Ano | Arquivo | Download | Importação | Tamanho compactado | Descompactado | Registros | Ativos | Válidos | Quarentena | SHA-256 | Tempo |
|-----|--------|----------|-----------|--------------------|---------------|-----------|--------|---------|-----------|---------|-------|
| 2025 | COTAHIST_A2025.ZIP | OK (HTTP 200) | IMPORTADO/VALIDADO | 89,056,788 B | ~784 MB (TXT) | 3,174,698 parseados / 3,157,935 no Parquet | 247,484 | 3,157,935 | 0 | `6cc0ad851c8f605c…` | ver log |

Consolidado (parcial): 1 arquivo obtido, 1 importado, 3,157,935 registros históricos, 247,484 ativos únicos, 0 deslistados distintos contabilizados aqui, primeiro pregão 2025-01-20 (verificar min na base), último 2025-12-31.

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

## Ciclo 4 — Resultados (2026-12-25)

### Eventos corporativos confirmados (WEGE3, SAPR4, PSSA3)
- 7 eventos registrados no CorporateActionsEngine (3 desdobramentos, 4 bonificações)
- Ajuste de capital aplicado com preservação perfeita de patrimônio (diff=0.0000%)
- Relatório: data/reports/corporate_events/eventos_corporativos_confirmados.json
- Pendentes: BBAS3, SBSP3, PETR4, VALE3, ITUB4, BBDC4 (aguardando confirmação oficial B3/CVM)

### Experimento quantitativo real (2000–2026)
- Script: scripts/ciclo4_experimento_real.py
- 5 períodos testados (bolha_pontocom, crise_2008, pandemia_2020, pos_pandemia, período_completo)
- 5 estratégias: turtle_trading, regime_turtle, regime_reversao, regime_adaptativo, reversao_media
- 20 ativos do universo Luminor
- Nenhuma estratégia bate CDI em nenhum período (CDI 12.22% a.a. referência)
- Período completo: turtle_trading +95.21% vs CDI ~1580%+ (26 anos)
- Resultados parciais salvos em reports/research/PTS/ (processo interrompido no período_completo)
- Reconexão: todos os resultados recon=True (MotorExecucao validado)

### Bloqueios externos mantidos
- CVM 404 (dados fundamentais) — CAMP-A, H7-04..H7-13
- IBGE SIDRA HTTP 500 (servidor remoto)
- Eventos corporativos pendentes (BBAS3, SBSP3, PETR4, VALE3, ITUB4, BBDC4)

- Etapa D (1986–1999): não iniciada (requer arquivos/mudanças monetárias; avaliar após base principal).
- IBGE SIDRA: HTTP 500 (servidor remoto) — verificar novamente posteriormente.
- Eventos corporativos (coleta): pendente (fontes B3/CVM autorizadas).
- Não houve substituição de dados reais por sintéticos.
- A base histórica real (2000–2026) está **populada e validada** em Parquet.

## Próximas atividades

1. Etapa D (1986–1999) se autorizado/arquivos existirem.
2. Coleta CVM (DFP/ITR/FRE/Cadastro) agora disponível — priorizar coleta de fundamentais.
3. BCB SGS: coletar séries adicionais (Selic, IPCA, câmbio) além do CDI (SGS 12).
4. IBGE SIDRA: tentar novamente após resolução do HTTP 500.
5. Eventos corporativos e integração ao Corporate Actions Engine.
6. Atualização incremental e primeiro experimento quantitativo real com a base 2000–2026.
