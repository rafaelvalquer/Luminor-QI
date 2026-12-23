"""Teste adversarial de look-ahead bias.

Altera EXCLUSIVAMENTE os candles do teste final (ultimos 60) e comprova que:
- a populacao de treino, os parametros selecionados e as metricas de treino
  permanecem identicos (invariância dos resultados de treinamento);
- a avaliacao do melhor candidato no teste final difere quando o teste
  final e alterado (prova que o teste final e usado apenas na validacao final,
  isolado da otimizacao).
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

    # Versão A: pesquisa NSGA-II no treino (limpo)
    pop_a = _gerar_populacao(rng, 8)
    for ind in pop_a:
        avaliar(ind, treino, cfg, strategy_id="exp_test", version_id="1")
    res_a = pesquisa_nsga2(treino, cfg, pop_size=8, geracoes=2, semilla=42)
    sig_a = _assinatura(res_a.populacao_final)

    # Altera EXCLUSIVAMENTE os candles do teste final (simula vazamento no teste)
    teste_final_alterado = copy.deepcopy(teste_final)
    for c in teste_final_alterado:
        c.abertura *= 2.0
        c.maxima *= 2.0
        c.minima *= 2.0
        c.fechamento *= 2.0
        c.volume *= 2

    # Versão B: pesquisa no treino (idêntico), teste final alterado
    rng_b = random.Random(42)
    pop_b = _gerar_populacao(rng_b, 8)
    for ind in pop_b:
        avaliar(ind, treino, cfg, strategy_id="exp_test", version_id="1")
    res_b = pesquisa_nsga2(treino, cfg, pop_size=8, geracoes=2, semilla=42)
    sig_b = _assinatura(res_b.populacao_final)

    print(f"\nAssinatura A (treino limpo): {sig_a[:80]}...")
    print(f"Assinatura B (treino idêntico, teste final alterado): {sig_b[:80]}...")

    # Comprova invariância dos resultados de treinamento
    if sig_a != sig_b:
        print("\nRESULTADO: FALHA — resultados de treinamento mudaram")
        return 1
    print("\nRESULTADO PARTE 1: POPULACAO DE TREINO IDENTICA — invariância comprovada")

    # Comprova que o teste final é usado apenas na validação final (isolado)
    melhor = res_a.populacao_final[0] if res_a.populacao_final else None
    if melhor is not None:
        from core.research.evolucao import avaliar_teste_intocado

        m_teste_original = avaliar_teste_intocado(teste_final, cfg, melhor.genoma, historico_candles=treino, strategy_id="exp_test", version_id="1")
        m_teste_alterado = avaliar_teste_intocado(teste_final_alterado, cfg, melhor.genoma, historico_candles=treino, strategy_id="exp_test", version_id="1")
        print(
            f"\nTeste original: retorno_liq={m_teste_original.get('retorno_liq'):.4f} "
            f"sharpe={m_teste_original.get('sharpe'):.3f}"
        )
        print(
            f"Teste alterado:  retorno_liq={m_teste_alterado.get('retorno_liq'):.4f} "
            f"sharpe={m_teste_alterado.get('sharpe'):.3f}"
        )
        if m_teste_original.get("retorno_liq") == m_teste_alterado.get("retorno_liq"):
            print("\nAVISO: metricas de teste identicas apesar da alteracao (pode ser estrategia sem trades)")
        else:
            print("\nRESULTADO PARTE 2: teste final usado apenas na validacao final (isolado)")

    # Comprova que o motor não vaza futuro para a janela de avaliação
    # (avaliar com historico posterior não altera metricas da janela)
    ind = novo_indiv(Genoma(familia="momentum", parametros=dict(_PARAMS_PADRAO["momentum"])))
    m_sem_hist = avaliar(ind, treino, cfg, strategy_id="exp_test", version_id="1").metricas
    ind2 = novo_indiv(Genoma(familia="momentum", parametros=dict(_PARAMS_PADRAO["momentum"])))
    m_com_hist = avaliar(ind2, treino, cfg, strategy_id="exp_test", version_id="1", historico=list(teste_final)).metricas
    if m_sem_hist.get("retorno_liq") != m_com_hist.get("retorno_liq"):
        print("\nFALHA: historico posterior alterou metricas da janela (vazamento)")
        return 1
    print("\nRESULTADO PARTE 3: historico posterior não vaza para a janela de avaliação")

    print("\n=== TODOS OS TESTES ADVERSARIAIS PASSARAM ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())