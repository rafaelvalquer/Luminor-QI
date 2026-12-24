# Corporate Actions Data Model (V7.4)

Modelo por evento (ver `core/corporate_actions/data_model.py::EventoCorporativo`):

## Identificacao
- id (único, estável), instrumento_id (identificador permanente — ISIN preferencial),
- ticker_data (ticker na data), isin, cvm_code, cnpj, classe, moeda.

## Tipo
- Enum TipoEvento: desdobramento, grupamento, bonificacao, dividendo, jcp, restituicao,
  subscricao, direitos_preferenciais, alteracao_ticker, incorporacao, fusao, cisao,
  conversao_classe, cancelamento, resgate, outro. Tratamento específico por tipo
  (não fórmula genérica).

## Datas (Point-in-Time)
- data_anuncio, data_disponibilizacao, data_aprovacao, data_com, data_ex,
  data_efetiva, data_pagamento.
- Aplicação/ajuste usa data_ex (ou efetiva) e NUNCA eventos futuros (data_ex >
  data_simulacao ⇒ não aplica). Fonte de disponibilidade registrada separadamente.

## Atributos de evento
- fator (Decimal) de conversão de capital (desdobramento/grupamento/bonificacao/
  conversao): Q_nova = Q_antiga * F; P_equivalente = P_antigo / F.
- qtd_anterior / qtd_posterior (Decimal).
- valor_por_acao (Decimal) para proventos/JCP (fluxo, não fator de preço).
- fonte, url_documento, hash_documento, versao.

## Qualidade / governança
- status: CONFIRMADO | PENDENTE_CONFIRMACAO | QUARENTENA | RECEBIO_NAO_CONFIRMADO.
- confianca (baixa/media/alta), historico de alteracoes (versao, quem, quando, o que).
- Aplicação somente CONFIRMADO; idempotente por id (um evento aplicado uma vez);
  eventos futuros não aplicados (PIT); republicação = nova versao (não duplica efeito).

## Matemática (precisão)
- Decimal para valores; fator racional/decimal preciso; evitar arredondamento.
- Desdobramento F>1: Q*F, P/F, ret ajustado = (P*F)/P_ant − 1.
- Grupamento F<1 (ex. 10→1 = 0.1): fracoes e eventual liquidacao financeira de fracoes.
- Bonificacao F=1+bonus (ex. 1.30): Q*1.3, P/1.3; separar preservacao de fiscal.
- Dividendos/JCP: reconhecimento no direito (data ex), credito no pagamento, tributacao
  configurada, reinvestimento opcional; NUNCA contabilizar duas vezes (preco ajustado
  nao inclui provento; total_return inclui uma vez).
- Composicao de fatores multiplos (sucessivos/mesmo dia) por produto; idempotencia.

## Camadas de dados (ETAPA 5)
RAW (imutavel) / NORMALIZED / CAPITAL_ADJUSTED (capital apenas) / TOTAL_RETURN
(capital+proventos) / POINT_IN_TIME (disponibilidade na data) / QUARANTINE
(nao validado). Precos reais para execucao de ordens; ajustados causalmente para
indicadores quando apropriado; aplicar eventos a posicoes/patrimonio no MotorExecucao.
