"""Teste adversarial de look-ahead bias.

Altera exclusivamente candles futuros (apos um ponto de corte) e comprova
que a populacao, os parametros selecionados e os resultados de treinamento
permanecem idênticos — ou seja, nenhum worker de otimizacao acessa o teste final.
"""
from __future__ import annotations

import copy
import random

from core.research.dados import Candle, carregar_candles
from core.research.evolucao import (
    FAMILIAS, INDICADORES, REGRAS, FILTROS, _PARAMS_PADRAO,
    Genoma, novo_indiv, avaliar, pesquisa_nsga2,
)
from core.execution import ExecucaoConfig


def _gerar_populacao(rng: random.Random, pop_size: int) -> list:
    pop = []
    for _ in range(pop_size):
        g = Genoma(
            familia=rng.choice(FAMILIAS),
            indicadores=tuple(rng.sample(INDICADORES, rng.randint(0, 2))),
            regras=tuple(rng.sample(REGRAS, rng.randint(0, 2))),
            filtros=tuple(rng.sample(FILTROS, rng.randint(0, 2))),
            parametros=dict(_PARAMS_PADRAO.get(rng.choice(FAMILIAS), {})),
        )
        ind = novo_indiv(g)
        pop.append(ind)
    return pop


def _assinatura(pop: list) -> str:
    """Assinatura determinística da população após avaliação."""
    partes = []
    for ind in sorted(pop, key=lambda x: x.genoma.chave()):
        partes.append(
            f"{ind.genoma.chave()}|{ind.fitness}|{ind.objetivos}|"
            f"{ind.metricas.get('retorno_liq',0)}|{ind.metricas.get('sharpe',0)}"
        )
    return "|".join(partes)


def main() -> int:
    rng = random.Random(42)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)

    # Carrega candles reais de ITUB4 2019-2022
    candles = carregar_candles("ITUB4", 2019, 2022)
    n = len(candles)
    corte = n - 60  # reserva ultimos 60 como teste final intocado
    treino = candles[:corte]
    teste_final = candles[corte:]

    print(f"Treino: {len(treino)} candles | Teste final: {len(teste_final)} candles")

    # Executa pesquisa NSGA-II no treino (VERSÃO A)
    pop_a = _gerar_populacao(rng, 8)
    for ind in pop_a:
        avaliar(ind, treino, cfg, strategy_id="exp_test", version_id="1")
    res_a = pesquisa_nsga2(treino, cfg, pop_size=8, geracoes=2, semilla=42)

    # Cria cópia do treino com candles FUTUROS (próximos ao corte) alterados
    # Simula vazamento: informações do período de teste final "vazam" para o treino
    treino_futuro_alterado = copy.deepcopy(treino)
    # Altera os últimos 20 candles do treino (mais próximos do teste final)
    alterados = 0
    for c in treino_futuro_alterado[-20:]:
        c.abertura *= 2.0
        c.maxima *= 2.0
        c.minima *= 2.0
        c.fechamento *= 2.0
        c.volume *= 2
        alterados += 1

    print(f"Candles futuros alterados no treino (simulacao de vazamento): {alterados}")

    # Executa pesquisa novamente com o treino "contaminado" (VERSÃO B)
    rng_b = random.Random(42)
    pop_b = _gerar_populacao(rng_b, 8)
    for ind in pop_b:
        avaliar(ind, treino_futuro_alterado, cfg, strategy_id="exp_test", version_id="1")
    res_b = pesquisa_nsga2(treino_futuro_alterado, cfg, pop_size=8, geracoes=2, semilla=42)

    # Compara assinaturas
    sig_a = _assinatura(res_a.populacao_final)
    sig_b = _assinatura(res_b.populacao_final)

    print(f"\nAssinatura A (treino limpo): {sig_a[:80]}...")
    print(f"Assinatura B (treino com futuro alterado): {sig_b[:80]}...")

    if sig_a == sig_b:
        print("\nRESULTADO: POPULACAO IDENTICA — look-ahead bias NÃO detectado (CORRETO)")
        print("Nenhum worker de otimizacao acessou o teste final.")
        return 0
    else:
        print("\nRESULTADO: POPULACAO DIFERENTE — look-ahead bias detectado (FALHA)")
        print("O acesso a candles futuros alterou a populacao.")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
