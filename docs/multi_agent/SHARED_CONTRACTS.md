# SHARED_CONTRACTS.md — Contratos Compartilhados (Luminor QI)

Contratos versionados entre agentes. Nenhum agente altera unilateralmente.

## 1. Identidade histórica do ativo

- `ativo_id`: identidade interna estável (UUID/sequencial).
- `ticker`: símbolo exibido.
- `ticker_original`: ticker no momento do registro.
- `data_listagem` / `data_deslistagem`: janela de existência.
- `tipo_ativo`: ordinária, preferencial, units, ETF, etc.

## 2. Candle OHLCV

- `ativo_id`, `ticker`, `data`, `frequencia`.
- `abertura`, `maxima`, `minima`, `fechamento`: preços em Decimal.
- `volume`: quantidade negociada (inteiro).
- `volume_financeiro`: volume × preço de referência (Decimal).
- `qtd_negocios`: número de negócios.
- `candle_original_id`, `evento_corporativo_id`, `ajustado`, `versao`, `origem`.
- Metadados: `data_referencia`, `data_divulgacao`, `data_disponibilizacao`, `data_coleta`.

Regras:
- `volume_financeiro` = volume × preço de referência.
- Ajuste preserva valor financeiro quando aplicável.
- Original nunca é modificado; ajuste é cópia com versão incrementada.

## 3. Eventos corporativos

- `tipo`: dividendo, jcp, bonificacao, desdobramento, grupamento, subssecao, fusao, incorporacao, alteracao_ticker.
- `data_evento`, `data_declaracao`, `data_divulgacao`, `data_disponibilizacao`.
- `valor` (proventos) e `fator` (split, grupamento, bonificação).
- `versao`, `origem`, `data_coleta`.

Regras PIT:
- Acessível apenas quando divulgação/disponibilização ≤ data de referência (política ativa).
- Evento futuro bloqueado.
- Fator inválido (≤ 0, não numérico, NaN/Infinity) rejeitado.
- Idempotência por `evento_corporativo_id`.

## 4. Relógio de simulação

- `data_atual` e `hora` (timezone explicit).
- Avanço por pregão útil via calendário.
- Separado da data de referência do PIT.

## 5. Market Snapshot

- `data`, `ativo_id`, `ticker`, `candle`, `indicadores`, `regime`, `versao`.
- Imutável após criação.

## 6. Resultado de indicador

- `nome`, `valor`, `atualizado_em`, `versao`, `warmup_completo`.

## 7. Classificação de regime

- `regime`, `probabilidade`, `confianca`, `data_ref`, `metodo`, `versao`.

## 8. Provedores e armazenamento

- Adapter com `health_check`, `listar_ativos`, `obter_candle`, `obter_serie`, `obter_eventos`.
- Repositório com `salvar`, `obter_por_id`, `listar_por_ativo`.
- Erros tipados: `ProviderError`, `RepositoryError`, `PITBlockedError`.

## 9. Precisão numérica

- Preços e volumes financeiros em `Decimal`.
- Séries numéricas em `float64` para indicadores vetorizados, com documentação de precisão.
- Nunca arredondar antes do cálculo final; arredondar apenas na persistência/exibição.

## 10. Erros e exceções

- `LuminorError` base.
- `PITBlockedError`, `InvalidFactorError`, `DataQualityError`, `ProviderError`, `RepositoryError`.

## Versionamento

- `v1.0` inicial. Mudanças requerem aprovação do coordenador e registro em DEPENDENCY_MATRIX.md.