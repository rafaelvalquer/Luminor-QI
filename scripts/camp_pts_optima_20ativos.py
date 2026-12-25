"""CAMP-PTS-Optima-20Ativos: otimização Optuna com 20 ativos no treino.

O treino e 2021-2024; o teste intocado e 2025-2026. O parametro 2021-2026 e
apenas avaliacao principal, nao usado na selecao. A otimizacao usa TPE com
processos paralelos, 16 workers por padrao, e mapeamento E_STRAT correto.

A selecao e feita apenas pelo excesso de retorno sobre o CDI acumulado no
treino. O teste e o principal sao reportados fora da amostra, sem reutilizacao
para escolher parametros ou remover resultados.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution.engine import ExecucaoConfig
from core.macro.cdi import cdi_acumulado
from scripts.camp_pts_motor import ATIVOS_20, _carregar_series, carregar_series_warmup
from scripts.camp_pts_optima import E_STRAT, TESTE, TREINO, _executar, _tune_parallel

ESTRATEGIAS_LISTA = ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]

CFG = ExecucaoConfig(
    capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
    slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
    desfase_execucao=1, taxa_cdi_diaria=None,
)


def _cdi(ini, fim):
    try:
        valor, dias = cdi_acumulado(ini, fim)
        return float(valor), int(dias)
    except Exception:
        return float("nan"), 0


def _salvar(out, resultados):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    os.replace(tmp, out)


def _por_acao(series, nome, params_opt, cfg, data_inicio, cdi_ret):
    saida = {}
    for ticker, s in series.items():
        r = _executar({ticker: s}, nome, params_opt, cfg, data_inicio=data_inicio)
        if r["status"] in ("ok", "zero_ops") and r["retorno"] is not None:
            saida[ticker] = {
                "status": r["status"], "retorno": float(r["retorno"]),
                "ordens": int(r["ordens"]),
                "excesso_vs_cdi": float(r["retorno"]) - float(cdi_ret),
            }
        else:
            saida[ticker] = {
                "status": r["status"], "retorno": None, "ordens": 0,
                "detalhe": r["detalhe"], "excesso_vs_cdi": None,
            }
    validos = [v["retorno"] for v in saida.values() if v["retorno"] is not None]
    return {
        "n": len(validos),
        "positivos": sum(1 for v in validos if v > 0),
        "media": (sum(validos) / len(validos)) if validos else None,
        "mediana": sorted(validos)[len(validos) // 2] if validos else None,
        "min": min(validos) if validos else None,
        "max": max(validos) if validos else None,
        "por_acao": saida,
    }


def _resumo(seed, trials, nome, best_opt, best_train, series_tr, series_te,
            series_pr, ini_te, ini_pr, cdi_tr, cdi_te, cdi_pr):
    params_strat = E_STRAT[nome](best_opt)
    tr = _executar(series_tr, nome, best_opt, CFG)
    r_te = _executar(series_te, nome, best_opt, CFG, data_inicio=ini_te)
    r_pr = _executar(series_pr, nome, best_opt, CFG, data_inicio=ini_pr)
    tr_acao = _por_acao(series_tr, nome, best_opt, CFG, None, cdi_tr)
    te_acao = _por_acao(series_te, nome, best_opt, CFG, ini_te, cdi_te)
    pr_acao = _por_acao(series_pr, nome, best_opt, CFG, ini_pr, cdi_pr)
    return {
        "seed": seed, "trials": trials, "estrategia": nome,
        "best_params_optuna": best_opt, "params_estrategia": params_strat,
        "treino_portfolio": best_train,
        "treino_excesso_cdi": (best_train - cdi_tr) if best_train is not None else None,
        "treino_20_por_acao": tr_acao,
        "teste_status": r_te["status"], "teste_portfolio": r_te["retorno"],
        "teste_excesso_cdi": (r_te["retorno"] - cdi_te)
        if r_te["retorno"] is not None else None,
        "ordens_teste": r_te["ordens"], "detalhe_teste": r_te["detalhe"],
        "teste_20_por_acao": te_acao,
        "principal_20_portfolio": r_pr["retorno"],
        "principal_20_excesso_cdi": (r_pr["retorno"] - cdi_pr)
        if r_pr["retorno"] is not None else None,
        "principal_20_por_acao": pr_acao,
        "detalhe": tr["detalhe"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--trials", type=int, default=30,
                    help="trials por estrategia e semente (padrao: 30)")
    ap.add_argument("--workers", type=int, default=16,
                    help="processos workers paralelos (padrao: 16)")
    ap.add_argument("--seeds", default="42,43,44",
                    help="sementes TPE separadas por virgula (padrao: 42,43,44)")
    ap.add_argument("--strategies", default=",".join(ESTRATEGIAS_LISTA),
                    help="estrategias separadas por virgula")
    ap.add_argument("--out",
                    default=os.path.join(ROOT, "reports", "research", "PTS",
                                        "pts_optima_20ativos.json"))
    args = ap.parse_args()

    nomes = [x.strip() for x in args.strategies.split(",") if x.strip()]
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]
    if not nomes or not seeds or args.trials <= 0:
        print("Parametros invalidos: --trials, --seeds e --strategies.", flush=True)
        return 2

    series_tr = _carregar_series(ATIVOS_20, *TREINO)
    series_te, ini_te = carregar_series_warmup(ATIVOS_20, *TESTE, warmup_dias=250)
    series_pr, ini_pr = carregar_series_warmup(ATIVOS_20, 2021, 2026, warmup_dias=250)
    cdi_tr, dias_tr = _cdi(*TREINO)
    cdi_te, dias_te = _cdi(*TESTE)
    cdi_pr, dias_pr = _cdi(2021, 2026)
    print(f"20 ativos: treino={len(series_tr)} teste={len(series_te)} "
          f"principal={len(series_pr)} | CDI treino={cdi_tr:.4%} ({dias_tr}d) "
          f"teste={cdi_te:.4%} ({dias_te}d) principal={cdi_pr:.4%} ({dias_pr}d)",
          flush=True)

    resultados = []
    for nome in nomes:
        if nome not in E_STRAT:
            print(f"  {nome}: nao em E_STRAT, ignorado", flush=True)
            continue
        print(f"\n=== {nome} ===", flush=True)
        for seed in seeds:
            print(f"  seed={seed} trials={args.trials}", flush=True)
            try:
                best_opt, best_train, _study = _tune_parallel(
                    nome, series_tr, CFG, args.trials,
                    workers=args.workers, seed=seed,
                )
                linha = _resumo(seed, args.trials, nome, best_opt, best_train,
                                series_tr, series_te, series_pr, ini_te, ini_pr,
                                cdi_tr, cdi_te, cdi_pr)
                resultados.append(linha)
                print(f"    treino={best_train:+.2%} teste={linha['teste_portfolio']} "
                      f"principal20={linha['principal_20_portfolio']} "
                      f"ordens={linha['ordens_teste']}", flush=True)
            except Exception as exc:
                print(f"    ERRO: {exc}", flush=True)
                resultados.append({"seed": seed, "trials": args.trials,
                                   "estrategia": nome, "erro": str(exc)})
            _salvar(args.out, resultados)

    # Selecao por treino apenas: para cada estrategia, a linha com maior
    # excesso sobre o CDI acumulado no treino, independentemente do teste.
    por_estrategia = {}
    for r in resultados:
        if r.get("erro") or r.get("treino_excesso_cdi") is None:
            continue
        nome = r["estrategia"]
        atual = por_estrategia.get(nome)
        if atual is None or r["treino_excesso_cdi"] > atual["treino_excesso_cdi"]:
            por_estrategia[nome] = r

    saida = {
        "gerado_por": "scripts/camp_pts_optima_20ativos.py",
        "ativos": len(ATIVOS_20),
        "treino": list(TREINO), "teste": list(TESTE),
        "principal": [2021, 2026],
        "cdi_treino_acumulado": cdi_tr, "cdi_teste_acumulado": cdi_te,
        "cdi_principal_acumulado": cdi_pr,
        "trials_por_estrategia_semente": args.trials,
        "workers": args.workers, "sementes": seeds,
        "estrategias": por_estrategia,
        "todas_linhas": resultados,
    }
    _salvar(args.out, saida)
    print(f"\nSalvo: {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
