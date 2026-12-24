# FINANCIAL_ENGINE_AUDIT.md — Luminor QI V6.2 (ETAPAS 2 e 3)

> Auditoria do MotorExecucao como fonte única da verdade, custos, Buy & Hold
> correto e comparabilidade. Motor: `core/execution/engine.py` (v5.1.0).

## 1. Inventário auditado

Entrada/saída, ordem, stop/alvo, custos, slippage, caixa, patrimônio, exposição,
reconciliação, liquidação final. Todos os scripts experimentais passam pelo
motor (`core.research.dados.avaliar_estrategia` / `avaliar_sinal_motor`).

## 2. Cenários de conhecimento matemático (R$ 100.000)

Cenário: compra de 100 ações a R$ 20 (R$ 2.000) e venda de 100 a R$ 22
(R$ 2.200); lucro bruto R$ 200.

| Cenário | Custos | Resultado esperado | Resultado medido |
|---------|--------|--------------------|------------------|
| Zero custos/slippage, 100 ações | 0 | caixa R$ 100.200, PnL R$ 200 | caixa 100.200, PnL 200, recon ✓ |
| Base (0,3%+0,3%+0,1%) | ver §3 | PnL < 200, custos > 0 | caixa 100.170,43; custos 25,17; recon ✓ |
| Prejuízo 100@20→100@18 | 0 | PnL −200 | −200 ✓ |
| Duas voltas 20→22→20 | 0 | 2 trades no ledger | 2 trades; 1ª +200; 2ª liquidação 0 ✓ |
| Alavancagem fator=5 | — | **não** pode alavancar | limitado a 1,0 + alerta ✓ |
| Stop 5% (20→18,5) | 0 | saída por stop, PnL −150 | motivo "stop", −150 ✓ |
| Alvo 10% (20→22) | 0 | saída por alvo, PnL +200 | motivo "alvo", +200 ✓ |
| Venda sem posição | — | rejeitada/alerta, sem patrimônio | rejeitada/alerta ✓ |
| Caixa insuficiente (fator=1+custos altos) | altas | caixa não negativo | caixa > 0 ✓ |

Correções aplicadas no motor (V6.2):
1. **Sem alavancagem:** `fator_alocacao` limitado a 1,0 (alerta se >1).
2. **Caixa não negativo:** quantidade limitada ao máximo que o caixa cobre
   com custos; caso contrário, ordem rejeitada com alerta.
3. **Execução em abertura** do pregão de execução (não no fechamento do bar do
   sinal), com `desfase_execucao`; sem look-ahead.
4. **Stop/alvo com gap:** executa na pior/best case (abertura se já cruzou);
   motivo registrado ("stop"/"alvo"/"sinal"/"liquidacao_final").
5. **Liquidação final** no fechamento do último pregão (não abertura).
6. **Exposição e turnover** expostos (`exposicao_serie`, `turnover`), enabling
   comparabilidade.

Reconciliação: `patrimônio_final = caixa + Σ(qtd × preço)` e
`Σ(custos das ordens) = custos_total`; `reconciliado=True` nos cenários acima.

## 3. Cenários de custos (documentados; a base não traz tabela de tarifas)

| Cenário | Corretagem | Emolumentos | Slippage/lado | Uso |
|---------|-----------|-------------|---------------|-----|
| Otimista | 0,20% | 0,20% | 0,05% | limite inferior plausível |
| Base | 0,30% | 0,30% | 0,10% | padrão das campanhas |
| Conservador | 1,00% | 0,50% | 0,50% | teste de robustez |

Fontes: as tarifas não estão no COTAHIST; são **assunções operacionais
explícitas** (não derivadas de dados), usadas para sensibilidade. Não se
reduziram custos para aprovar estratégias: o cenário conservador é o do teste
de sobrevivência.

Sensibilidade separada: spread/liquidez (`limite_liquidez`), slippage e
frequência operacional (turnover) são parâmetros independentes; turnover
exposto por execução.

## 4. Buy & Hold correto (ETAPA 3)

`core.research.dados.buy_and_hold` executa via MotorExecucao: alocação 100%,
sem stop/alvo, compra na abertura do 2º pregão, mantém, liquida no último
fechamento. Não usa diferença de preços. Resultado: exposição média ≈ 1,0,
turnover ≈ 2 (compra+liq), reconciliação ✓.

Comparação com o falso B&H (último−primeiro preço) mostra diferença por custos,
execução e eventos (ex.: WEGE3 2010–2026: B&H bruto 1,5629 vs ajustado 9,2515
em 2010–2026, com desdobramentos 2015/2021).

## 5. Comparabilidade (exposição/turnover)

- Toda comparação usa mesmo período, capital, custos e disponibilidade.
- Estratégias com baixa exposição (ex.: 4%) **não** são comparadas direto a
  100% sem ajuste. Reporta-se: retorno absoluto, exposição média, turnover e
  retorno ajustado à exposição (`retorno/liquido / exposição_media`), com
  ressalva de que esse último é apenas para comparação de exposição e não
  substitui risco ajustado (Sharpe).
- Estratégias sem operações são classificadas **SEM OPERAÇÕES**, não Sharpe 0/neutro.

## 6. Referências

- **CDI / Ibovespa / caixa:** não disponíveis na base (sem arquivos). Não
  inventados. Usam-se B&H (por ativo) e controle aleatório com exposição
  comparável quando aplicável.
- Controles aleatórios com exposição comparável: gerados com mesma alocação e
  frequência, para referência de retorno esperado zero (após custos).

## 7. Conclusão da auditoria financeira

- Motor reconciliado nos cenários de conhecimento; correções de alavancagem,
  caixa, execução (abertura), stop/alvo (motivo/gap) e liquidação aplicadas.
- Custos documentados como assunções, com três cenários e sensibilidade.
- B&H via motor correto; comparabilidade por exposição/turnover.
- Proventos/CDI/Ibovespa indisponíveis → formalizado, não inventado.
