"""Laboratório quantitativo contínuo (V5).

Integra em um ciclo continua GERAR -> TESTAR -> OTIMIZAR -> VALIDAR ->
CLASSIFICAR -> REGISTRAR -> EVOLUIR os módulos recém implementados:

- core.research.dados: candles OHLC reais (B3 COTAHIST/Parquet) e
  avaliação padronizada via MotorExecucao (custos, slippage, ledger).
- core.research.evolucao: genes estruturais, invalidação de fitness,
  NSGA-II (Pareto, dominância, crowding), penalidade de complexidade,
  walk-forward e teste final intocado.
- core.research.homologacao: gates DSR/PBO/multi-test, controle de viés.
- core.research.persistencia: transações, UNIQUE, checkpoints, retry.

Primeira bateria (5 ativos): ITUB4, BBAS3, PETR4, VALE3, WEGE3.
Referência Buy and Hold (B&H) registrada junto para comparação.

Uso:
    python -m scripts.laboratorio_quant --db data/lab.db --ativos ITUB4,BBAS3,PETR4,VALE3,WEGE3
"""
from __future__ import annotations

import argparse
import json
import time
from typing import Any

from core.execution import ExecucaoConfig
from core.research.dados import avaliar_estrategia, carregar_candles
from core.research.evolucao import (
    Genoma,
    Indiv,
    avaliar,
    avaliar_teste_intocado,
    validar_walkforward,
)
from core.research.homologacao import CriteriosHomologacao, homologar
from core.research.persistencia import LaboratorioDB

_ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

# Parametros da bateria inicial (pequenos para demonstrar a integridade)
_POP_SIZE = 6
_N_GENERACAS = 2
_ANOINI = 2019
_ANOFIN = 2022  # bloco de treino; teste final intocado = ultimo ano de janela


def sinal_buy_hold(precos: list[float], i: int, **params: Any) -> int:
    """Sinal B&H: compra no primeiro candle e mantem posicao (sem vendas)."""
    return 1 if i <= 0 else 0


def sinal_neutro(precos: list[float], i: int, **params: Any) -> int:
    return 0


def _avaliar_genoma(
    db: LaboratorioDB,
    exp_id: str,
    ativo: str,
    genoma: Genoma,
    cfg: ExecucaoConfig,
    candles: list[Any],
    n_trials: int,
) -> dict[str, Any] | None:
    """Avalia um genoma (no bloco de treino) e persiste o candidato."""
    ind = None
    from core.research.evolucao import novo_indiv

    ind = novo_indiv(genoma)
    avaliar(ind, candles, cfg)
    m = ind.metricas
    aprovado = bool(m.get("reconciliado", 0.0) == 1.0 and m.get("n_trades", 0.0) > 0)
    cid = db.salvar_candidato(
        exp_id,
        None,
        genoma,
        m,
        fitness=ind.fitness,
        objetivos=ind.objetivos,
        aprovado=aprovado,
        motivos_rejeicao=None if aprovado else "reconciliacao_falhou_ou_zero_trade",
    )
    # Homologacao (DSR/PBO)
    retornos = m.get("retornos_diarios") or []
    res = homologar(
        retornos_teste=list(retornos) if retornos else [],
        n_operacoes=m.get("n_operacoes", 0.0),
        reconciliado=m.get("reconciliado", 0.0),
        retorno_liq_teste=m.get("retorno_liq", 0.0),
        n_trials=n_trials,
        p_valores=None,
    )
    if res.aprovada:
        db.salvar_homologacao(cid, res)
    else:
        db.salvar_homologacao(cid, res)
    return {
        "id": cid,
        "genoma": genoma.chave(),
        "metricas": m,
        "avaliado": aprovado,
    }


def executar_ativo(
    db: LaboratorioDB,
    ativo: str,
    *,
    cfg: ExecucaoConfig,
    pop_size: int = _POP_SIZE,
    n_geracoes: int = _N_GENERACAS,
    janela_final: int = 60,
    criterios: CriteriosHomologacao | None = None,
) -> dict[str, Any]:
    """Executa uma bateria de um ativo: NSGA-II + walk-forward + teste final intocado."""
    criterios = criterios or CriteriosHomologacao()
    time.perf_counter()
    candles = carregar_candles(ativo, _ANOINI, _ANOFIN)
    if len(candles) < 500:
        raise RuntimeError(f"{ativo}: dados insuficientes ({len(candles)} candles)")
    n = len(candles)
    # bloco de treino e teste final intocado (ultimo janela_final candles)
    corte = n - janela_final
    treino = candles[:corte]
    teste_intocado = candles[corte:]

    exp_id = db.iniciar_experimento(
        f"exp_{ativo}_nsga2",
        ativo,
        ano_ini=_ANOINI,
        ano_fim=_ANOFIN,
        dataset_hash=None,
    )

    # ETAPA OTIMIZAR: pesquisa NSGA-II no bloco de treino
    from core.research.evolucao import pesquisa_nsga2

    res = pesquisa_nsga2(treino, cfg, pop_size=pop_size, geracoes=n_geracoes, semilla=42)
    # ETAPA CLASSIFICAR: selecao por retorno liquido (ranking de Pareto)
    melhores: list[Indiv] = sorted(
        res.fronteira_pareto,
        key=lambda x: x.metricas.get("retorno_liq", 0.0),
        reverse=True,
    )
    # ETAPA VALIDAR + CLASSIFICAR por candidato: registra cada individuo avaliado
    n_trials = max(1, pop_size * (n_geracoes + 1))
    for ind in melhores[:pop_size]:
        _avaliar_genoma(db, exp_id, ativo, ind.genoma, cfg, treino, n_trials)

    # ETAPA REGISTRAR: teste final intocado para o melhor
    melhor = melhores[0] if melhores else None
    if melhor is not None:
        m_final = avaliar_teste_intocado(teste_intocado, cfg, melhor.genoma)
        # walk-forward validacao do mesmo genoma
        wfv = validar_walkforward(treino, cfg, melhor.genoma, janela_treino=180, janela_teste=60)
        # homologacao com retornos do teste final
        retornos_final = m_final.get("retornos_diarios") or []
        res_hom = homologar(
            retornos_teste=list(retornos_final),
            n_operacoes=m_final.get("n_operacoes", 0.0),
            reconciliado=m_final.get("reconciliado", 0.0),
            retorno_liq_teste=m_final.get("retorno_liq", 0.0),
            n_trials=n_trials,
            matriz_folds=None,
        )
        # B&H referencia (mesmo ativo, teste final, sinal neutro)
        exp_bh = db.iniciar_experimento(f"exp_{ativo}_bh", ativo, ano_ini=_ANOINI, ano_fim=_ANOFIN)
        m_bh = avaliar_estrategia(
            teste_intocado, sinal_buy_hold, {}, cfg
        )  # B&H: compra no primeiro candle, mantem ate o final
        cid_bh = db.salvar_candidato(
            exp_bh, None, Genoma(familia="buy_hold"), m_bh,
            aprovado=False, motivos_rejeicao="referencia_BH",
        )
        db.salvar_homologacao(cid_bh, res_hom)
        # salvar resultado final
        db.salvar_resultado_final(
            exp_id,
            ativo,
            melhor.genoma,
            {
                "retorno_liq_teste": m_final.get("retorno_liq", 0.0),
                "sharpe_teste": m_final.get("sharpe", 0.0),
                "n_operacoes_teste": m_final.get("n_operacoes", 0.0),
                "mdd": m_final.get("mdd", 0.0),
                "reconciliado": m_final.get("reconciliado", 0.0),
                "walkforward_estabilidade": wfv.get("estabilidade_walkforward"),
                "homologacao": {
                    "aprovada": res_hom.aprovada,
                    "motivos": res_hom.motivos,
                    "dsr": res_hom.dsr,
                    "pbo": res_hom.pbo,
                },
            },
        )
        return {
            "ativo": ativo,
            "n_candles": n,
            "n_treino": corte,
            "n_teste_intocado": janela_final,
            "melhor_genoma": melhor.genoma.chave(),
            "metricas_final": {k: v for k, v in m_final.items() if k != "retornos_diarios"},
            "homologacao": {
                "aprovada": res_hom.aprovada,
                "motivos": res_hom.motivos,
                "dsr": res_hom.dsr,
                "pbo": res_hom.pbo,
            },
            "wfv": {
                "n_janelas": wfv.get("n_janelas"),
                "estabilidade": wfv.get("estabilidade_walkforward"),
            },
        }
    raise RuntimeError(f"{ativo}: nenhum individuo avaliado")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/lab.db")
    ap.add_argument("--ativos", default=",".join(_ATIVOS_DEFAULT))
    ap.add_argument("--pop-size", type=int, default=_POP_SIZE)
    ap.add_argument("--n-geracoes", type=int, default=_N_GENERACAS)
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    db = LaboratorioDB(args.db)
    resultados: list[dict[str, Any]] = []
    for ativo in ativos:
        try:
            r = executar_ativo(
                db,
                ativo,
                cfg=ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0),
                pop_size=args.pop_size,
                n_geracoes=args.n_geracoes,
            )
            resultados.append(r)
            print(json.dumps({"ativo": ativo, "ok": True, "melhor": r.get("melhor_genoma")}, default=str))
        except Exception as exc:
            print(json.dumps({"ativo": ativo, "ok": False, "erro": str(exc)}, default=str))
    print("\n=== Resumo ===")
    for r in resultados:
        if r.get("ativo"):
            h = r.get("homologacao", {})
            print(
                f"{r['ativo']}: genoma={r.get('melhor_genoma')} "
                f"retorno_liq_final={r['metricas_final'].get('retorno_liq', 0):.4f} "
                f"homologado={h.get('aprovada')} (motivos={h.get('motivos')})"
            )
    db.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
