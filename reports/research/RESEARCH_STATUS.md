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

## Campanha EXP-A — em execucao

- Universo: ITUB4, BBAS3, PETR4, VALE3, WEGE3
- Periodos: 2019_2022 (994 c/ativo) e 2010_2014 (1238 c/ativo) — unicos com dados suficientes para todos os 5 ativos
- Parametros: pop=32, geracoes=20, janela_final=60, seed=42
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV + correcao multipla hipotese
- Relatorios: reports/research/exp-a/ (relatorio_exp_a.md, resultados_exp_a.csv, resultados_exp_a.json)
- Banco: data/lab_exp_a.db (SQLite)
- Iniciado em: 2026-12-23 (processo background PID 4136, max_workers=4)
- Periodos 2008_2009, 2015_2016, 2020, 2021_2022, 2023_2024: < 500 candles para pelo menos um ativo -> ignorados neste lote (necessariam reducao do threshold ou janelas menores)

### Periodos economicos planejados para EXP-A
1. bolha_pontocom_crise_2000_2002
2. alta_commodities_2003_2007
3. crise_financeira_global_2008_2009 (EM EXECUCAO)
4. recuperacao_pos_crise_2010_2014
5. crise_politica_economica_2015_2016
6. recuperacao_lenta_2017_2019
7. pandemia_2020
8. alta_juros_inflacao_2021_2022
9. juros_elevados_2023_2024
10. periodo_corrente_2025_2026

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
