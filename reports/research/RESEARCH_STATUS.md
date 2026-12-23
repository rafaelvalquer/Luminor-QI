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
| EXP-A | 5 | 32 | 20 | ~6.560 por periodo | EM EXECUCAO (1 periodo: crise 2008-2009) |
| EXP-B | 20 | 64 | 50 | ~129.280 | PENDENTE (aguarda EXP-A) |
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

## Campanha EXP-B — EM EXECUCAO

- Universo: 20 ativos
- Parametros: pop=64, geracoes=50, paciencia=8, max_workers=4, historico desde 2000
- Periodos iniciais: 2019_2022
- Lote 1 (ITUB4, BBAS3, PETR4, VALE3, WEGE3) em execucao (PID 49900)
- Relatorios: reports/research/exp-b/

## Proximas acoes

1. Iniciar EXP-A nos periodos curtos com threshold ajustado (janela_final menor).
2. Iniciar EXP-B (20 ativos, pop=64, geracoes=50) — requer mais tempo/memoria.
3. Especializacao por setor e regime de mercado.
4. Combinacao de indicadores (ensemble) e validacao fora da amostra.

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

1. Aguardar termino do EXP-A (periodo crise 2008-2009).
2. Consolidar resultados e gerar relatorio markdown.
3. Executar EXP-A nos demais periodos economicos.
4. Iniciar EXP-B (20 ativos, pop=64, geracoes=50).
