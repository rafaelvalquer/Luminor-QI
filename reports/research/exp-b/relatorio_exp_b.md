# Relatorio Quantitativo — Campanha EXP-B

Gerado em: 2026-12-23T08:35:33.470722
Commit: 855090e7dfa6
Seed: 42
Tempo total de processamento: 438.5s

## Universo de ativos (20)

ITUB4, BBAS3, BBDC4, SANB11, TAEE4, EGIE3, CPFE3, SAPR4, SBSP3, WEGE3, LEVE3, EMBR3, PETR4, VALE3, KLBN4, MDIA3, ABEV3, PSSA3, BBSE3, FLRY3

## Parametros da campanha EXP-B

- Populacao: 16
- Geracoes: 10
- Janela teste final: 60 candles (intocado)
- Motor: core.execution.MotorExecucao (versao 5.1.0)
- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV
- max_workers: 4 (limite de memoria)

## Resultados por ativo e periodo

| Ativo | Periodo | Retorno Liq | Sharpe | MDD | N Ops | Homologado | DSR | PBO | Motivos |
|-------|---------|-------------|--------|-----|-------|------------|-----|-----|---------|
| ITUB4 | bolha_pontocom_crise_2000_2002 | ERRO | — | — | — | — | — | — | ITUB4: dados insuficientes (0 candles) |
| ITUB4 | alta_commodities_2003_2007 | ERRO | — | — | — | — | — | — | ITUB4: dados insuficientes (0 candles) |
| ITUB4 | crise_financeira_global_2008_2009 | ERRO | — | — | — | — | — | — | ITUB4: dados insuficientes (153 candles) |
| ITUB4 |  | 0.0000 | 0.000 | 0.0000 | 0 | Nao | 0.000 | 0.000 | sem_operacoes_no_teste_final; sharpe_teste_below:0.00; dsr_below:0.000; pbo_nao_calculado_sem_matriz_de_folds; p_valor_corrigido_nao_disponivel |
| ITUB4 | crise_politica_economica_2015_2016 | ERRO | — | — | — | — | — | — | ITUB4: dados insuficientes (495 candles) |

## Conclusoes científicas

- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.
- Resultados negativos sao preservados como conhecimento cientifico.
- O teste final reservado nunca alimentou qualquer geracao de otimizacao.

## Proximas hipoteses de pesquisa

- Expandir para 50+ ativos (EXP-C).
- Especializacao por setor e regime de mercado.
- Combinacao de indicadores (ensemble) e validacao fora da amostra.
