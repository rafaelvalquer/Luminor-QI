# DATA_INTEGRITY.md — Integridade dos dados (ETAPA 1 / P0)

Estado: **parcial**. A separação de séries e o motor de eventos/CANTILHEN
implementados e testados; a **ingestão legítima de eventos reais está bloqueada**
por falta de fonte verificada (não inventamos dados).

## 1. Fonte de preços atual

- `data/curated/b3/cotahist/ano=*/ *.parquet` (B3 COTAHIST, 2000-2026), lida via
  DuckDB (pyarrow/fastparquet não instalados).
- Esquema: `data_pregao, codneg, preult, quatot, voltot, faccot, indopc, ...`.
- **Preços são brutos (negociações), não ajustados por eventos.** `faccot` é
  majoritariamente 1 (identidade) e `indopc` não fornece datas de evento de forma
  confiável; **não há datas de desdobramento/provento confiáveis** neste dataset.
- Conclusão: o pipeline de preços hoje usa retornos de **preço bruto** (sem
  proventos, sem ajuste de capital) → **risco de contaminação** em desdobramentos/
  pagamentos dentro da janela (ex.: SAPR4 2020-03-30). Não corrigido por falta de
  fonte de eventos.

## 2. Séries financeiras separadas (implementado — `core/corporate_actions/pipeline.py`)

- `original`: preço bruto.
- `ajustado_capital`: preço ajustado por desdobramento/grupamento/bonificacao
  (sem proventos).
- `retorno_total`: ajustado + proventos/JCP reinvestidos (provento contado **uma
  vez**; ajuste de capital não inclui provento).
- `volume_ajustado`: volume em unidades de ação (ajustado em eventos de capital).
- `registros`, `quarentena`, `avisos`: rastro de aplicação/quarentena.

Testes determinísticos (`tests/test_corporate_actions_pipeline.py`) comprovam:
preservação de `preco × quantidade` em desdobramento 2:1, grupamento 1→5 e
bonificação; ausência de dupla contabilização de provento na série de retorno
total; eventos não validados/quarentena não são aplicados; evento fora da
cobertura vira registro de quarentena (sem aplicar).

## 2.1 Point-in-time (modelo implementado)

`Evento` carrega `data_anuncio`, `data_disponivel`, `data_ex`, `data_pagamento`,
`data_efetiva`. A aplicação usa `data_ex`/`data_efetiva` (direito/ex), respeitando
que sinais históricos só usariam dados disponíveis até a data (a escolha de qual
data usar é configurável por tipo; documentar por evento). Campos distintos
existem para distinguir anúncio/disponibilização/direito/ex/pagamento/efetiva.

## 3. Motor de eventos corporativos (`core/corporate_actions/engine.py`)

- `listar_eventos`/`obter_eventos_disponiveis` retornam **vazio** neste ambiente
  (sem fonte verificada oficial). Não há eventos reais registrados para aplicação
  automática no pipeline.
- **Eventos documentados (confirmados por fontes secundárias) em**
  `core/corporate_actions/confirmed_events.py`:
  - WEGE3: split 2x (2015-04-01), bonus 1.30x (2018-04-25), split 2x (2021-04-28)
  - SAPR4: split 3:1 (2020-03-30), bonus 1.25x (2002-03-22)
  - PSSA3: bonus 2x (2021-10-21), split 3:1 (2008-03-31)
- **Eventos pendentes (sem fonte confirmada) para:**
  BBAS3, SBSP3, PETR4, VALE3, ITUB4, BBDC4.
- Testes registram esse bloqueio (`test_eventos_corporativos_bloqueio_registrado`).

## 4. Bloqueios e próximos passos (legítimos)

- **Fonte de eventos**: necessário provedor legítimo/licenciado (ex.: B3 Dados
  Abertos — casos corporativos, ou provedor pago) com verificação de licença de
  uso comercial. Até lá: **não injetar eventos**.
- Enquanto bloqueado: rodar pesquisas com retornos de preço, **registrado como
  limitação**, e priorizar retornos de total onde houver série ajustada legítima.
- Não eliminar retornos extremos legítimos: valores extremos por evento real devem
  ser mantidos e documentados; apenas eventos **não ajustados** devem ser
  tratados quando a fonte disponível.
- Integração ao MotorExecucao: contabilidade de quantidade/custo médio/proventos/
  direitos (ETAPA 1.3) pendente de usar eventos reais; com eventos sintéticos os
  testes de preservação passam, mas homologação exige eventos reais.

## 5. Checagens de sanidade do painel

- Séries com saltos inconsistentes (ex.: fator 10/100) devem ser sinalizadas para
  revisão como possível evento não ajustado (não corrigidas automaticamente).
- Retornos extremos preservados e registrados, não eliminados.
