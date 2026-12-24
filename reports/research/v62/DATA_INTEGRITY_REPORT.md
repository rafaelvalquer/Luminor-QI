# DATA_INTEGRITY_REPORT.md — Luminor QI V6.2 (ETAPA 1)

> Auditoria da base histórica, eventos corporativos, volume e integridade.
> Fonte: COTAHIST B3 (CSV em `storage/`, 2001–2026). Parquet curado ausente;
> o fallback CSV é usado. Nenhum dado fictício foi criado.

## 1. Método

- Leitura dos CSVs COTAHIST (`storage/*COTAHIST*.csv`) via parser próprio
  (`core.research.dados._candles_do_csv`) e auditoria independente com DuckDB.
- Detecção de eventos por razão preço/volume financeiro (`core.research.ajustes`).
- Ajuste retrospectivo de desdobramentos/grupamentos/bonificações, preservando
  o preço bruto e gerando séries ajustadas + manifesto.
- Integridade: duplicatas, OHLC inconsistente, preços não positivos, volume zero,
  saltos de calendário, extrema |ret|>20%.
- Hashes SHA-256 por ativo (bruto e ajustado).

## 2. Achados críticos e correções (V6.2)

### 2.1 Volume financeiro errado (corrigido)
- **Bug:** o fallback CSV usava `preofv` (preço de oferta) como volume financeiro.
- **Correção:** usar `voltot` (valor total negociado). Verificado em PETR4
  2000-06-21: `voltot=77.168.683,7` vs `preofv=42`.
- Arquivo: `core/research/dados.py` (`_candles_do_csv`).

### 2.2 Filtro indevido de PN (corrigido)
- **Bug:** o fallback descartava linhas cujo `especi` não contivesse "ON",
  excluindo PETR4 e SAPR4 (cujo `especi` é "PN *"/"PN").
- **Correção:** remover o filtro; seleção por `codneg` exato. PETR4/SAPR4
  passaram a carregar (ex.: PETR4 6.686 candles; SAPR4 6.021).

### 2.3 Fator de cotação (`faccot`) usado como lote (corrigido)
- **Bug:** `lote` era setado com `faccot` (fator de cotação), não lote.
- **Correção:** `lote=1` e novo campo `fator_cotacao=faccot`, incluído no hash.
  Observação: PETR4 tem `faccot=1000` em parte de 2000 (convenção legada);
  o ajuste de desdobramento cobre a descontinuidade de preço.

### 2.4 Desdobramentos/grupamentos não ajustados (corrigidos)
Detectados e ajustados retroativamente (preços anteriores ajustados; ex e
posteriores preservados; volume financeiro preservado; quantidade ajustada):

| Ativo | Data | Tipo | Fator | Evidência (razão vol. fin.) |
|-------|------|------|-------|-----------------------------|
| PETR4 | 2000-06-23 | desdobramento | 10 | 0,59 |
| PETR4 | 2005-09-01 | desdobramento | 4 | 0,72 |
| PETR4 | 2008-04-28 | desdobramento | 2 | 0,79 |
| BBAS3 | 2007-06-04 | desdobramento | 3 | — |
| BBAS3 | 2024-04-16 | desdobramento | 2 | — |
| VALE3 | 2004-08-19 | desdobramento | 3 | — |
| VALE3 | 2006-05-22 | desdobramento | 2 | — |
| WEGE3 | 2015-04-01 | desdobramento | 2 | 1,14 |
| WEGE3 | 2021-04-28 | desdobramento | 2 | 2,25 |
| LEVE3 | 2012-05-15 | desdobramento | 3 | — |
| BBDC4 | 2004-03-22 | grupamento | 10 | — |
| BBDC4 | 2004-12-14 | desdobramento | 3 | — |
| BBDC4 | 2005-11-23 | desdobramento | 2 | — |
| BBDC4 | 2007-03-26 | desdobramento | 2 | — |
| SAPR4 | 2020-03-30 | desdobramento | 3 | 1,31 |
| PSSA3 | 2008-03-31 | desdobramento | 3 | 2,81 |
| PSSA3 | 2021-10-21 | desdobramento | 2 | 2,16 |

(Evidência de volume fin. reportada quando detectada; demais por razão preço
com fator limpo e volume financeiro relevante.)

**Efeito:** o salto do desdobramento desaparece na série ajustada.
Ex.: PETR4 2000-06-23 raw −90% → ajustado ~0; WEGE3 2021-04-28 raw −50,7% →
ajustado ~0; PSSA3 2008-03-31 raw −66,5% → ajustado ~0.

### 2.5 Quarentena (sem ajuste automático)
- **WEGE3 2007-01-15/16** (+28,6%/+38,9%) e **2007-02-02** (−28%): volume
  financeiro muito baixo (poucas centenas de ações) → artefato de iliquidez/
  pregão anômalo. Não ajustado; registrado em quarentena; a série ajustada
  mantém o movimento (não é eliminado).
- Regra: só fatores ≥2 limpos (±8%) com volume financeiro relevante (>R$100k)
  e razão de volume financeiro em [0,4; 4,0] são autoajustados; demais →
  quarentena/observação.

### 2.6 Linha malformada do COTAHIST
- Linha `BCBR20` (2002-05-17) com campo quotado contendo vírgula desalinha
  colunas (26 vs 25). O parser Python ignora/valida; a auditoria DuckDB usa
  `ignore_errors`. Impacto limitado a um ativo/linha; registrado.

## 3. Integridade por ativo (2000–2026)

| Ativo | Candles | Dup | OHLC inválido | Preço ≤0 | Vol zero | Extremos | Eventos ajustados |
|-------|--------|-----|---------------|----------|----------|----------|-------------------|
| PETR4 | 6.686 | 0 | 0 | 0 | 0 | 7 | 3 |
| SAPR4 | 6.021 | 0 | 0 | 0 | 0 | 1 | 1 |
| PSSA3 | 5.472 | 0 | 0 | 0 | 0 | 2 | 2 |
| WEGE3 | 4.907 | 0 | 0 | 0 | 0 | 9 | 2 (+1 quarentena) |
| BBAS3 | 6.683 | 0 | 0 | 0 | 0 | — | 2 |
| VALE3 | 6.680 | 0 | 0 | 0 | 0 | — | 2 |
| LEVE3 | 3.938 | 0 | 0 | 0 | 0 | — | 1 |
| BBDC4 | 6.686 | 0 | 0 | 0 | 0 | — | 4 |
| ITUB4 | 4.362 | 0 | 0 | 0 | 0 | — | 0 |
| BBSE3 | 3.388 | 0 | 0 | 0 | 0 | — | 0 |
| EGIE3 | 2.588 | 0 | 0 | 0 | 0 | — | 0 |

(WAGNER/extremos por ativo variam; os quatro primeiros estão detalhados.)

## 4. Hashes SHA-256 (2000–2026)

| Ativo | Hash bruto | Hash ajustado | Eventos |
|-------|-----------|---------------|---------|
| ITUB4 | a94aba38…cadb | a94aba38…cadb | 0 |
| BBSE3 | 1f8fa157…4c5 | 1f8fa157…4c5 | 0 |
| EGIE3 | e4c377a5…158f | e4c377a5…158f | 0 |
| PETR4 | 2f5c70e9…8716 | 5aa79454…77c7 | 3 |
| SAPR4 | fa78bb18…7f82c | f520bb01…641981 | 1 |
| WEGE3 | c5e973d6…b0b63c | 2f1938a8…7f | 2 |
| BBAS3 | 2b682402…5b8 | 7cefa089…55b5 | 2 |
| VALE3 | e1b1e4d2…380 | 0b594916…3517c95a | 2 |
| LEVE3 | 819f7f3e…ed76a32 | b9c97929…0f3a | 1 |
| BBDC4 | 9dd828cb…5fce | 7320333e…27a9efe1 | 4 |

(Hashes completos no JSON de auditoria / campanha.)

## 5. Limitações e formalizações

- **Proventos:** o CSV COTAHIST não contém dividendos/JCP; a série é de preço
  (sem proventos). Não se inventou provento. Classificação: retorno de preço,
  documentado; total return exigiria base de proventos (não disponível).
- **CDI/Ibovespa:** não há séries na base; referências macro/usado só B&H e
  controle aleatório com exposição comparável (ver FINANCIAL_ENGINE_AUDIT).
- **Fonte legítima:** eventos inferidos do próprio COTAHIST (razão preço/volume),
  origem "COTAHIST inferido"; sem consulta a fonte externa offline. Fator de
  cotação legado (PETR4 2000) tratado pelo ajuste de desdobramento.
- **Point-in-time:** o ajuste é retrospectivo (fator conhecido no ex); não usa
  informação futura para decisões passadas (testes adversariais aprovados).
  Proventos, quando presentes, deveriam respeitar data de disponibilização.

## 6. Reprodutibilidade

- `core/research/ajustes.py`, `core/research/dados.py`.
- Testes: `tests/test_v62_dados.py` (17 passando com o motor).
- Hash inclui `fator_cotacao`; ajuste determinístico (sem aleatoriedade).
