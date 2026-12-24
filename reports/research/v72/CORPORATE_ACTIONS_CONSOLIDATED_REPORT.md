# CORPORATE_ACTIONS_CONSOLIDATED_REPORT.md — V7.4 (Painel)

## O que foi feito (V7.4, P0-P6 + instrumentação)
1. **Auditoria/detecção executada** (CAMP-CA-A) sobre os 20 ativos (2000-2026): 351
   hipóteses de anomalias com fator estimado e gating de plausibilidade. Casos do
   plano confirmados como spikes: WEGE3 2021-04-28 (−50.7%, F2), SAPR4 2020-03-30
   (−65.45%, F3), SBSP3 2026-04-29 (−80.2%, F5), PSSA3 2008-03-31 (−66.5%, F3) e
   2021-10-21 (−49.5%), PETR4 2000-06-23 (−90%, F10) e 2005-09-01 (−75.2%, F4),
   além de outros (KLBN4, MDIA3, LEVE3, BBDC4, VALE3, FLRY3, CPFE3, ITUB4...).
   **Todos PENDENTE_CONFIRMACAO** — nenhum ajuste aplicado.
2. **Modelo de dados e registro** (`core/corporate_actions/data_model.py`): evento com
   todos os campos do plano (identificador permanente, ISIN/CNPJ/classe, tipo, datas
   anúncio/disponibilização/aprovação/com/ex/efetiva/pagamento, fator Decimal,
   quantidades, valor/ação, moeda, fonte/URL/hash, versão, status, confiança, histórico),
   idempotent por id, PIT (evento futuro não aplica), aplicação sequencial idempotente,
   composição de fatores por produto. 18 testes (incl. casos de referência WEGE3 2x,
   SAPR4 3x, grupamento 10→1, bonus 30%, múltiplos, fracões, duplicado, futuro,
   não confirmado, preservação, não-criação de capital).
3. **Detecção** (`anomaly_detection.py`): MAD/quantis + ratios de fatores comuns
   (1.1–10 e fracionários) com gating de plausibilidade (evita falso positivo de
   movimentos de mercado); gera hipóteses, nunca ajustes.
4. **Reprocessamento** (`reprocess.py`): RAW→normalized→capital_adjusted com PIT e
   preservação; sem confirmados, adjusted=raw (integridade registrada); quarentena.
5. **Decomposição da perda FBC (−98.9%)**: ajuste hipotético de 216 spikes NÃO
   recupera a perda (delta −0.3%); dominante é custos/turnover e/ou comportamento
   da estratégia, não os spikes (report; ressalva de interação).
6. **Integracao CA-APM** (position_management/ca_integration.py): PosicaoCA escala quantidade/stop/alvo/trailing por F no evento (desdobramento 2x -> stop 90->45, alvo 110->55, qtd 100->200; grupamento 10->1 inverso), preservando nivel relativo e evitando STOP/TP artificial no split (testado: 50 > stop-ajustado-45, nao falso stop); PIT (evento futuro nao afeta decisao passada). 8 testes.
7. **Detector** com corroboracao de volume (olume_ratio, advisory) e gating de fator comum.
8. **Docs/registros**: master plan, data model, metodologia (docs/data); source
   registry, status por ativo, validação, consolidado, reconciliação, anomalies,
   coverage, pending (reports/data); antes/depois + decomposição (v72).

## Bloqueios críticos (externos, legítimos)
- **Confirmação documental** de eventos (B3/CVM/companhias) não disponível/verificada
  neste ambiente → 0 CONFIRMADOS → sem ajuste em séries de backtest.
- CVM endpoints 404 (verificado); B3/CVM/companhias coleta/licença não integrada.

## O que NÃO foi feito (e por quê)
- Não aplicar fatores estimados sem confirmação (viola o plano).
- Não inventar eventos/datas.
- Não reescrever séries de pesquisa como se corrigidas (contaminação conhecida permanece;
  resultados antigos preservados e marcados).

## Próximos (viáveis sem bloqueio)
- Refinar detector (correlação com volume, reconhecimento de múltiplos eventos,
  ticker changes) e reduzir falsos positivos.
- Construir pipeline de ingestão de confirmação (quando fonte disponível) com validação.
- Reexecutar FBB/FBC/APM **após** confirmação, comparando antes/depois com a mesma
  configuração (isolando o impacto dos dados) — já com motor causal, custos e gate.
- Retomar ampliação 50/100 e atualização incremental.
## Correcao matematica de direcao (V7.4 critica)
O reprocessamento DIVIDIA precos pos-evento pelo fator (agravava desdobramentos). Corrigido para P_ajustado = P_bruto * F_acumulado (progressivo; multipl. no split, div. em bonificacao). Testes: split2x/3x e grupamento 10:1 -> retorno ajustado 0%; SAPR4 14.30->4.94 F3 -> 14.82 (+3.64%). Decomposicao recalculada com a direcao correta: raw -98.91% vs ajustado-hipoteses -98.64% (delta +0.27%). A conclusao anterior (ajuste nao recupera) usava o bug de divisao.
## Eventos confirmados documentalmente
WEGE3: 2015 desdobramento 100% (2x, 2015-04-01), 2018 bonificacao 30% (F1.30, 2018-04-25), 2021 desdobramento 100% (2x, 2021-04-28) — fonte WEG RI FAQ. Reprocessado e validado (sem saltos ajustados < -40%). Demais permanecem PENDENTES. Ver reports/data/CORPORATE_ACTIONS_CONFIRMED.md.
