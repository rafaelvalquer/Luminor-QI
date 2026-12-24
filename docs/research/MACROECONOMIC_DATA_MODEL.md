# MACROECONOMIC_DATA_MODEL.md — Modelo macroeconômico (V7 / Fase 2)

## 1. Fontes
BCB (dadosabertos.bcb.gov.br, API SGS/SGS series), IBGE (SIDRA), e complementares
legítimas. Registrar licença/uso.

## 2. Série (metadados)
- id/fonte (BCB SGS nº, IBGE SIDRA tabela/variável), nome, unidade, frequência
  (diária/mensal/trimestral), período mínimo/máximo, metodologia, estado (atual).
- data_referencia, data_divulgacao (quando conhecida), data_disponibilizacao,
  revisões/vintages (se houver), hash, versão do fetch.

## 3. Séries prioritárias (a validar)
Selic, CDI, IPCA, IGP-M, PIB, IBC-Br, câmbio, desemprego, produção industrial,
vendas varejo, atividade econômica, crédito, inadimplência, expectativas, curva de
juros (quando legitimamente disponível), commodities relevantes.
Cliente implementado: BCB SGS (ex.: 11=Selic, 432=CDI, 433=IGP-M — confirmar).

## 4. Point-in-time e vintages
- Senso comum: usar o valor **conhecido na data**; se só houver valor revisado
  (SGS retorna o mais recente por data de referência), registrar LIMITação e
  excluir de homologações PIT estritas que dependam do valor na data; usar em
  regime/exploração com ressalva.
- Vintages: se disponíveis, preservar cada versão e consultar por ts.
- `limiacao_vintages()` documenta a limitação do SGS.

## 5. Regimes causais (Fase 2 item 8)
Estados: expansão, desaceleração, recessão, recuperação, inflação crescente/
decrescente, juros crescente/decrescente, política restritiva/expansionista,
câmbio valorização/desvalorização, estresse financeiro.
Métodos: Markov/HMM, GMM, PCA, change point, Bayesian online CP, clustering.
Implementado: HMM 2-estados com ajuste em janela expansiva/reajuste periódico
(`core/macro/regimes.py`), causal (sem futuro), probabilidades (não rótulos rígidos).
Regra: nunca usar estados suavizados com conhecimento futuro.

## 6. Uso em fatores/estratégias
Fator macro (nível/vol de Selic/CDI, P(recessão)) alinhado por data (lag de
disponibilização); em validação PIT, respeitar disponibilização; registrar
exposição/turnover/custos; comparar com B&H/CDI/igual peso; não exigir superior
em todos os períodos (avaliar função/carteira).
