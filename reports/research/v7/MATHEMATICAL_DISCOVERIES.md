# MATHEMATICAL_DISCOVERIES.md — Descobertas matemáticas (V7)

> Descobertas/formulários testados; distinguir descoberta de validação.

## Implementações matemáticas (V7)
- **Fundamental PIT:** máquina de estados com procedência temporal (referência/
  publicação/disponibilização), versões/reapresentações, quarentena STRICT;
  seleção de vigente por (conta, período) com maior referência/versão disponível.
  Testado (test_fundamental_pit.py): divulgação futura não altera passado;
  reapresentação só vigente após disponibilização; histórico completo preservado.
- **Indicadores setor-aware:** mapas de indicadores por setor (bancos/seguradoras
  sem dívida bruta/EBITDA industrial); ausente → None (não zero).
- **Regimes causais:** HMM 2-estados com ajuste em janelas fixas a partir de
  min_train, previsão por bloco, probabilidades (não rótulos rígidos); causal
  (testado: adicionar futuro não altera passado).
- **IC (Spearman)** por data (transversal) com ICIR, t, **Holm-Bonferroni** e
  **estabilidade 2-metades** (`scripts/v7_fator_inferencia.py` → FACTOR_INFERENCE),
  distinguindo significância de estabilidade (momentum_126 significativo mas
  instável; low-vol negativo significativo; macro não significativo).
- **Cliente BCB SGS chunked por ano** (evita teto da API) com cache e validação.

## Descobertas a validar
- Nenhuma vantagem preditiva robusta confirmada nesta execução (CAMP-B pendente de
  conclusão/inferência formal). Fundamentais: sem dados (bloqueio).

## Notas
- Não há descoberta de fórmula multiplicativa/GP V7 ainda (depende de dados/fatores).
