# DATA_DICTIONARY.md — Dicionário de Dados

## Convenções

Todos os timestamps são armazenados em UTC.  
Todos os valores monetários são armazenados em centavos (inteiros) para evitar problemas de ponto flutuante.  
Todos os dados devem conter metadados de temporalidade.

## Tabelas Principais

### ativos (ativos)

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único do ativo |
| ticker | VARCHAR(10) | Ticker do ativo (ex: ITUB4, WEGE3) |
| nome | VARCHAR(255) | Nome da empresa |
| setor | VARCHAR(100) | Setor de atuação |
| sub_setor | VARCHAR(100) | Sub-setor |
| segmento | VARCHAR(100) | Segmento de listagem (N1, N2, Novo Mercado, etc.) |
| tipo | VARCHAR(20) | Tipo (ON, PN, UNIT, ETF, etc.) |
| data_listagem | DATE | Data de listagem |
| data_deslistagem | DATE | Data de deslistagem (NULL se ainda listado) |
| ativo | BOOLEAN | Se o ativo está ativo |
| criado_em | TIMESTAMP | Data de criação do registro |
| atualizado_em | TIMESTAMP | Data de última atualização |

### candles (dados de mercado)

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| ativo_id | UUID | Referência ao ativo |
| data | DATE | Data do candle |
| periodo | VARCHAR(10) | Período (1m, 5m, 15m, 30m, 1h, 1d, 1w, 1M) |
| abertura | DECIMAL(18,4) | Preço de abertura |
| maxima | DECIMAL(18,4) | Preço máximo |
| minima | DECIMAL(18,4) | Preço mínimo |
| fechamento | DECIMAL(18,4) | Preço de fechamento |
| volume | BIGINT | Volume de ações |
| volume_financeiro | DECIMAL(18,4) | Volume financeiro |
| qtd_negocios | INTEGER | Quantidade de negócios |
| data_referencia | DATE | Data de referência |
| data_divulgacao | DATE | Data de divulgação |
| data_disponibilizacao | DATE | Data de disponibilização |
| data_coleta | TIMESTAMP | Data de coleta |
| versao | INTEGER | Versão do dado |
| origem | VARCHAR(100) | Provedor de origem |

### eventos_corporativos

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| ativo_id | UUID | Referência ao ativo |
| tipo | VARCHAR(50) | Tipo (dividendo, jcp, bonificacao, desdobramento, grupamento, subssecao, fusao, incorporacao, alteracao_ticker) |
| data_declaracao | DATE | Data de declaração |
| data_ex | DATE | Data ex |
| data_pagamento | DATE | Data de pagamento |
| valor | DECIMAL(18,4) | Valor do evento |
| data_referencia | DATE | Data de referência |
| data_divulgacao | DATE | Data de divulgação |
| data_disponibilizacao | DATE | Data de disponibilização |
| data_coleta | TIMESTAMP | Data de coleta |
| versao | INTEGER | Versão do dado |
| origem | VARCHAR(100) | Provedor de origem |

### fundamental_dados

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| ativo_id | UUID | Referência ao ativo |
| periodo | VARCHAR(20) | Período (trimestral, anual) |
| ano | INTEGER | Ano |
| trimestre | INTEGER | Trimestre (1-4, NULL se anual) |
| receita | DECIMAL(18,4) | Receita líquida |
| lucro | DECIMAL(18,4) | Lucro líquido |
| ebitda | DECIMAL(18,4) | EBITDA |
| divida | DECIMAL(18,4) | Dívida bruta |
| patrimonio | DECIMAL(18,4) | Patrimônio líquido |
| fluxo_caixa | DECIMAL(18,4) | Fluxo de caixa |
| p_l | DECIMAL(18,4) | Preço/Lucro |
| p_vp | DECIMAL(18,4) | Preço/Valor Patrimonial |
| ev_ebitda | DECIMAL(18,4) | EV/EBITDA |
| margem_bruta | DECIMAL(5,4) | Margem bruta |
| margem_liquida | DECIMAL(5,4) | Margem líquida |
| data_referencia | DATE | Data de referência do balanço |
| data_divulgacao | DATE | Data de divulgação |
| data_disponibilizacao | DATE | Data de disponibilização |
| data_coleta | TIMESTAMP | Data de coleta |
| versao | INTEGER | Versão do dado |
| origem | VARCHAR(100) | Provedor de origem |

### indicadores_macro

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| indicador | VARCHAR(50) | Nome do indicador (selic, ipca, dolar, cdi, pib, etc.) |
| valor | DECIMAL(18,4) | Valor do indicador |
| data_referencia | DATE | Data de referência |
| data_divulgacao | DATE | Data de divulgação |
| data_disponibilizacao | DATE | Data de disponibilização |
| data_coleta | TIMESTAMP | Data de coleta |
| versao | INTEGER | Versão do dado |
| origem | VARCHAR(100) | Provedor de origem |

### estrategias (base de conhecimento)

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| nome | VARCHAR(255) | Nome da estratégia |
| versao | VARCHAR(20) | Versão da estratégia |
| tipo | VARCHAR(50) | Tipo (global, setorial, individual, contextual) |
| setor | VARCHAR(100) | Setor (NULL se global) |
| regime | VARCHAR(50) | Regime de mercado (NULL se não contextual) |
| ativos_compatíveis | JSONB | Lista de tickers compatíveis |
| parametros | JSONB | Parâmetros da estratégia |
| regras_entrada | JSONB | Regras de entrada |
| regras_saida | JSONB | Regras de saída |
| stop | DECIMAL(18,4) | Stop loss |
| alvo | DECIMAL(18,4) | Take profit |
| qtd_operacoes | INTEGER | Quantidade de operações históricas |
| retorno_esperado | DECIMAL(18,4) | Retorno esperado |
| profit_factor | DECIMAL(18,4) | Profit Factor |
| drawdown_maximo | DECIMAL(18,4) | Drawdown máximo |
| resultado_oos | DECIMAL(18,4) | Resultado fora da amostra |
| data_pesquisa | TIMESTAMP | Data da pesquisa |
| status | VARCHAR(20) | Status (descoberta, validada, aprovada, rejeitada, obsoleta) |
| evidencias_deterioracao | JSONB | Evidências de deterioração |

### experimentos

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| identificador | VARCHAR(20) | ID do experimento (EXP-001, etc.) |
| hipotese | TEXT | Hipótese |
| objetivo | TEXT | Objetivo |
| fase | VARCHAR(10) | Fase do projeto (P0-P19) |
| status | VARCHAR(20) | Status (pendente, em_progresso, concluido) |
| decisao | VARCHAR(20) | Decisão (aprovado, reprovado, inconclusivo, requer_nova_pesquisa) |
| data_inicio | TIMESTAMP | Data de início |
| data_termino | TIMESTAMP | Data de término |
| created_at | TIMESTAMP | Data de criação |

### sinais_papel (paper trading)

| Campo | Tipo | Descrição |
|-------|------|-----------|
| id | UUID | Identificador único |
| estrategia_id | UUID | Referência à estratégia |
| ativo_id | UUID | Referência ao ativo |
| tipo | VARCHAR(10) | Tipo (compra, venda) |
| preco | DECIMAL(18,4) | Preço de execução |
| quantidade | INTEGER | Quantidade |
| data | TIMESTAMP | Data do sinal |
| status | VARCHAR(20) | Status (aberto, fechado, cancelado) |
| preco_stop | DECIMAL(18,4) | Preço de stop |
| preco_alvo | DECIMAL(18,4) | Preço de alvo |
| resultado | DECIMAL(18,4) | Resultado da operação |
| custos | DECIMAL(18,4) | Custos operacionais |

## Relacionamentos

- ativos → candles (1:N)
- ativos → eventos_corporativos (1:N)
- ativos → fundamental_dados (1:N)
- ativos → sinais_papel (1:N)
- estrategias → sinais_papel (1:N)

## Índices Recomendados

- candles(ativo_id, data, periodo)
- eventos_corporativos(ativo_id, data_ex)
- fundamental_dados(ativo_id, data_referencia)
- indicadores_macro(indicador, data_referencia)

## Observações

- Não utilizar balanços ou informações retrospectivamente corrigidas como se já estivessem disponíveis no passado.
- Todo dado deve ter data de referência, divulgação, disponibilização, coleta, versão e origem.
- Dados deslistados e incorporados devem ser preservados para backtesting histórico.