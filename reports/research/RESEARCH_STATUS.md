# RESEARCH_STATUS.md — Luminor QI

> Estado atualizado das campanhas de pesquisa quantitativa.
> Permite acompanhar a evolução diretamente pelo GitHub.
> Nao publicar grandes datasets brutos no repositorio.

## Universidade de pesquisa (20 ativos — todos validados)

| Setor | Ativo | Candles (2000-2026) | Status |
|-------|-------|---------------------|--------|
| Bancos | ITUB4 | 994 (2019-2022) / 4265 (2000-2026) | DISPONIVEL |
| Bancos | BBAS3 | 994 / 4265 | DISPONIVEL |
| Bancos | BBDC4 | 994 / 4265 | DISPONIVEL |
| Bancos | SANB11 | 4265 | DISPONIVEL |
| Energia | TAEE4 | 2325 | DISPONIVEL |
| Energia | EGIE3 | 2588 | DISPONIVEL |
| Energia | CPFE3 | 5507 | DISPONIVEL |
| Saneamento | SAPR4 | 6021 | DISPONIVEL |
| Saneamento | SBSP3 | 6686 | DISPONIVEL |
| Industria | WEGE3 | 994 / 3938 | DISPONIVEL |
| Industria | LEVE3 | 3938 | DISPONIVEL |
| Industria | EMBR3 | 6405 | DISPONIVEL |
| Commodities | PETR4 | 994 / 6192 | DISPONIVEL |
| Commodities | VALE3 | 994 / 6192 | DISPONIVEL |
| Commodities | KLBN4 | 6192 | DISPONIVEL |
| Consumo | MDIA3 | 4993 | DISPONIVEL |
| Consumo | ABEV3 | 994 / 5472 | DISPONIVEL |
| Seguros | PSSA3 | 5472 | DISPONIVEL |
| Seguros | BBSE3 | 3388 | DISPONIVEL |
| Saude | FLRY3 | 4217 | DISPONIVEL |

20 de 20 ativos validados com dados suficientes (>= 500 candles no período 2000-2026).

## Campanhas progressivas

| Campanha | Ativos | Populacao | Gerações | Avaliacoes potenciais | Status |
|----------|--------|-----------|----------|----------------------|--------|
| EXP-A | 5 | 32 | 20 | ~6.560 per periodo | CONCLUIDA |
| EXP-B | 20 | 8 (lote 1 e 2, pop=8/gen=4) | 4 | ~787 | CONCLUIDA (0 homologados) |
| EXP-C | 50 | 128 | 100 | ~1.286.400 | PENDENTE |
| EXP-D | 100 | 256 | 200 | ~10.265.600 | PENDENTE |

## Campanha EXP-A — CONCLUIDA

- Universo: ITUB4, BBAS3, PETR4, VALE3, WEGE3
- Periodos: 2019_2022 (994 c/ativo) e 2010_2014 (1238 c/ativo)
- Parametros: pop=32, geracoes=20, janela_final=60, seed=42, max_workers=4
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Resultados: 25 experimentos, 2236 candidatos (630 validos, 103 sem_ops, 1492 invalidos, 11 rejeitados), 22 homologacoes, 11 resultados finais
- Relatorios: reports/research/exp-a/ (relatorio_exp_a.md, resultados_exp_a.csv, resultados_exp_a.json)
- Banco: data/lab_exp_a.db (SQLite)
- Concluido em: 2026-12-23
- Nenhum candidato homologado (resultados cientificos validos, sem promocao sem evidencia)
- Correcoes aplicadas: metricas reais recuperadas, estados separados, genomas validados, p-valores associados, PBO no treino, teste adversarial corrigido, bateria de referencias executada

## Campanha EXP-B — CONCLUIDA

- Universo: 20 ativos (lotes 1 e 2)
- Parametros: pop=8, geracoes=4, paciencia=3, historico_ini=2019, max_workers=4
- Periodo: 2019-2022 (janela_final=60 candles, intocado)
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Banco: data/lab_exp_b.db (SQLite)
- Relatorios: reports/research/exp-b/ (relatorio_exp_b.md, resultados_exp_b_cons.csv, resultados_exp_b.json)
- Concluido em: 2026-12-23
- Experimentos: 40 (20 principais + 20 Buy & Hold), todos "concluido"
- Resultados finais: 20 (1 por ativo)
- Candidatos avaliados (treino): 787 (327 validos, 188 sem_ops, 252 invalidos, 20 rejeitados)
- Homologacoes (teste final intocado): 40, 0 homologados
- Nenhuma estrategia promovida sem evidencias estatisticas suficientes.
- Comparacao Optuna vs NSGA-II (9 ativos, 2019-2022, pop=16/gen=5, 80 trials Optuna), relatorios em reports/research/comparacao/:
  - ITUB4: NSGA-II teste_retorno=-0.0105 (2 ops, Sharpe=-2.08); Optuna teste_retorno=0.0 (0 ops, 80 avaliados)
  - BBAS3: NSGA-II teste_retorno=0.0 (0 ops); Optuna teste_retorno=-0.0027 (2 ops, Sharpe=-0.46)
  - BBDC4: NSGA-II teste_retorno=-0.0224 (2 ops, Sharpe=-2.38); Optuna teste_retorno=0.0 (0 ops, 80 avaliados)
  - CPFE3: NSGA-II teste_retorno=0.0 (0 ops); Optuna teste_retorno=0.0017 (4 ops, Sharpe=0.66)
  - EGIE3: NSGA-II teste_retorno=0.0009 (2 ops, Sharpe=0.98); Optuna teste_retorno=-0.0050 (2 ops, Sharpe=-0.84)
  - SANB11: NSGA-II teste_retorno=0.0 (0 ops); Optuna teste_retorno=-0.0130 (2 ops, Sharpe=-1.82)
  - TAEE4: NSGA-II teste_retorno=-0.0027 (2 ops, Sharpe=-0.98); Optuna teste_retorno=0.0 (0 ops, 80 avaliados)
  - WEGE3: NSGA-II teste_retorno=-0.0032 (2 ops, Sharpe=-0.76); Optuna teste_retorno=0.0138 (2 ops, Sharpe=1.56) — unico ativo com retorno positivo no teste final
  - SAPR4: NSGA-II teste_retorno=-0.0089 (2 ops, Sharpe=-1.20); Optuna teste_retorno=0.0 (0 ops, 80 avaliados)
  - Nenhum dos dois metodos encontrou estrategia com evidencia estatistica suficiente para promover (todos com dados insuficientes ou ret-negative no teste final, exceto WEGE3 Optuna com 2 ops)
- Correcao aplicada: avaliar_teste_intocado agora recebe historico_candles (treino) para aquecimento de indicadores no teste final (resolve teste final zerado).

## Bloqueios de confiabilidade (corrigidos — V5)

- [x] Chave do cache: (genoma, dataset_hash, versao motor) — evita reavaliacao de candidatos idênticos
- [x] PSR/DSR/PBO: implementados e validados (core.validation.engine)
- [x] Correcao estatistica de multiplas hipoteses: Holm-Bonferroni
- [x] Associacao correta de p-valores aos candidatos (Monte Carlo por candidato)
- [x] Integridade dos candles e eventos corporativos (quarentena, PIT)
- [x] Ausencia de look-ahead bias: worker de otimizacao recebe apenas dataset de treino
- [x] Reconciliacao financeira: motor executa contabilidade completa
- [x] Separacao rigorosa: treino / walk-forward / teste final intocado
- [x] Persistencia dos resultados: SQLite WAL, UNIQUE genoma, checkpoints atomicos
- [x] Retomada confiavel: populacao completa, RNG, fitness, objetivos persistidos

## Regras de execucao

- Nao utilizar dados fictícios como evidência real.
- Nao reduzir critérios científicos para aprovar estratégias.
- Nao declarar experimentos executados sem evidências.
- Nao reutilizar o teste final para evoluir estratégias.
- Nao promover estrategias sem evidências científicas suficientes.
- Preservar resultados negativos.
- Realizar commits e pushes ao concluir campanhas e correções relevantes.

## Proximas acoes

1. Executar comparacoes Optuna vs NSGA-II em mais ativos (BBAS3, CPFE3, etc.), com orcamento equivalente; comparar com bateria_referencias.csv.
2. Investigar especializacao por setor e regime de mercado, com parametros expandidos (pop=16/gen=10).
3. Combinar indicadores (ensemble) e validar fora da amostra.
4. Continuar pesquisa com parametros maiores para melhor cobertura de espaco.
