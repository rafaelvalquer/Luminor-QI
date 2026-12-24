# CORPORATE_ACTIONS_CONFIRMED.md — Eventos CONFIRMADOS documentalmente (V7.4)

## Confirmado com fonte oficial
**WEGE3** — fonte: WEG RI, "Perguntas frequentes" (ri.weg.net/perguntas-frequentes),
secao "Já ocorreu algum desdobramento ou bonificação de ações?" (eventos após 2012):
- 2015 — **Desdobramento 100% (2x)** → data_ex provisoria 2015-04-01 (spike −49.2%, F2)
- 2018 — **Bonificação 30% (F=1.30)** → data_ex provisoria 2018-04-25 (spike −24.7%)
- 2021 — **Desdobramento 100% (2x)** → data_ex provisoria 2021-04-28 (spike −50.7%, F2)

Observacao: tipo e fator confirmados pelo RI; as DATAS-EX exatas devem ser confirmadas
no comunicado/ata (usamos a data do spike detectado como data_ex provisoria).
Implementado em `core/corporate_actions/confirmed_events.py`; reprocessado e validado
(em `tests/test_corporate_actions_model.py::test_weg3_confirmado_reprocessa_preserva`:
sem saltos ajustados < -40%, retornos ajustados pequenos nos eventos).

## Ainda PENDENTE de confirmacao documental
- SAPR4 2020-03-30 (-65.45%, F3), SBSP3 2026-04-29 (-80.2%, F5), PSSA3 2008-03-31
  (-66.5%, F3) e 2021-10-21 (-49.5%), PETR4 2000-06-23 (-90%, F10) e 2005-09-01
  (-75.2%, F4), BBAS3 2024-04-16 (-50.6%, F2), e demais hipoteses do detector —
  **pendentes** de fonte oficial (B3/CVM/companhias). NAO aplicados.
- 2014 WEGE bonificacao 30% (fora da janela analisada 2018+; registrado no RI).

## Regra
Somente CONFIRMADO entra em reprocessamento/ajuste. Pendente/quarentena = sem ajuste.
