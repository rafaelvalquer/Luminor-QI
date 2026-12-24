# FINANCIAL_CONSOLIDATED_REPORT.md — Consolidado Financeiro V7.1

Visao geral da ETAPAS 1-4 (integridade de dados, benchmarks, capital ocioso, alfa/risco),
com resultados executados e bloqueios honestos.

## 1. Integridade de dados (P0/P1)
- Eventos corporativos: motor de series separadas + testes de preservacao/sem
  dupla contabilizacao; ingestao real BLOQUEADA (fonte legitima pendente) —
  COTAHIST bruto, engine de CA stub. Ver DATA_INTEGRITY.md.
- SGS: 432=Meta Selic (confirmado); 11/12 (Selic/CDI diario) INCONFIAVEIS neste
  ambiente (~4-5% vs ~14% historico) -> CDI benchmark BLOQUEADO/nao verificado;
  7 Ibovespa (404) -> fonte dedicada. Ver SGS_AUDIT.md.

## 2. Benchmarks (P2) — core/benchmark/
- metrics: alfa/beta (Jensen, HAC), Sharpe/Sortino, drawdown, ES, Ulcer, recovery,
  Omega, TE, IR, Treynor, capture ratios, medir_tudo.
- cdi: composicao diaria + cenarios 90-110% + verificacao de identidade (gate).
- ibov: curva/metricas (fonte dedicada); falha sem fonte.
- buyhold: patrimonio, proventos (caixa/reinvest), reconciliacao, sem dupla contab.

## 3. Capital ocioso / alocacao (P3) — cash_allocation.py
- PoliticaCaixa (CDI/meta 90/100/105/110%, Selic, zero), exposicao 0-100%,
  vantagem_esperada / exposicao_desde_vantagem (ETAPA 30). Nao remunera em dobro.
- CAMP-FBA: 0% acao + caixa meta100 ~+91% (2021-2026) vs 0% sem remuneracao;
  100% acoes ~0%. (Meta Selic = proxy, nao CDI/receita.)

## 4. Alfa/risco (P4) — metrics + CAMP-FBA/FBB
- CAMP-FBA (5 ativos, 2021-2026): carteiras iguais ~0% (proxy), B&H PETR4 +43.8%
  (Sharpe 0.35, beta 1.09), estrategia exemplo mom20/60+custos -37.2% (alfa
  -0.066/an, beta 0.81) — negativo preservado.
- CAMP-FBB (NOVA vs ANTIGA): momentum60 +296% (Sharpe 2.56, alfa +23.7%/an);
  SMA20/60 -8.1%->+22.1% (efeito caixa no time-out); reversao20 -75% (negativo).
  Mom60 e mom_risco quase coincidentes (mesmo fundo de mercado+caixa); nao robustos
  fora desta janela (sem OOS/proventos/eventos).

## 5. Bloqueios / proximos
- Fontes legitimas: CDI/Selic diario correto, Ibovespa (B3), eventos corporativos
  licenciados, CVM (fundamentais). Atual: benchmarks/parciais, capital ocioso e
  alfabilidade parcial funcional.
- Proximos: integrar capital ocioso/alocacao/alfa ao MotorExecucao; CAMP-FBC
  (20 ativos, periods/regimes distintos); CSCV/PBO/DSR e decomposicao completa de
  resultados; portfoliu inteligente (ETAPAS 9-11) apos correcoes de dados.

## Nota de honestidade
Nenhuma estrategia homologada. Resultados dependem de janela 2021-2026 (alta +
Selic alta) e dados de preco bruto; nao sao OOS nem validos com proventos/eventos.
