"""Avalia a frente de Pareto do NSGA-II fora da amostra (teste 2025-2026 e 20 ativos).

Nao seleciona parametros com o teste: apenas reporta. A selecao permanece no
treino (NSGA-II). O teste e o principal 2021-2026 com 20 ativos sao usados para
verificar se a frente de Pareto nao e um artefato dos 5 ativos do treino.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series
from scripts.camp_pts_nsga2 import (ATIVOS_5, ESTRATEGIAS_LISTA, TREINO, TESTE,
                                   _cdi_total, _executar_full)
from scripts.camp_pts_por_acao_20 import ATIVOS_20
from core.execution.engine import ExecucaoConfig

CFG = ExecucaoConfig(
    capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
    slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
    desfase_execucao=1, taxa_cdi_diaria=None,
)


def _metrics(r):
    if r["status"] != "ok":
        return {"status": r["status"], "detalhe": r["detalhe"], "retorno": None,
                "ordens": 0, "maxdd": None, "custos": None}
    sol = r["sol"]
    return {"status": "ok", "detalhe": "", "retorno": r["retorno"],
            "ordens": r["ordens"], "maxdd": float(sol.max_drawdown) / 100.0,
            "custos": float(sol.custos_total) / CFG.capital_inicial}


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--nsga2", default="reports/research/PTS/pts_nsga2.json")
    ap.add_argument("--out", default="reports/research/PTS/pts_nsga2_teste.json")
    args = ap.parse_args()

    with open(args.nsga2, encoding="utf-8") as f:
        dados = json.load(f)

    series_teste = _carregar_series(ATIVOS_5, *TESTE)
    series_20 = _carregar_series(ATIVOS_20, 2021, 2026)
    cdi_te = _cdi_total(*TESTE)
    print(f"Teste 5 ativos: {len(series_teste)} | 20 ativos: {len(series_20)} | "
          f"CDI teste anualizado: {cdi_te:.4%}", flush=True)

    saida = {"gerado_por": "scripts/avaliar_nsga2.py", "teste": list(TESTE),
             "cdi_teste_anualizado": cdi_te, "estrategias": []}

    for bloco in dados:
        nome = bloco["estrategia"]
        if nome not in ESTRATEGIAS_LISTA:
            continue
        print(f"\n=== {nome} ===", flush=True)
        pontos = []
        for p in bloco["frente_pareto"]:
            params = p["params"]
            rt = _executar_full(series_teste, nome, params, CFG)
            mt = _metrics(rt)
            por_acao = {}
            for ticker in series_20:
                r = _executar_full({ticker: series_20[ticker][1]}, nome, params, CFG)
                por_acao[ticker] = _metrics(r)
            pos = sum(1 for v in por_acao.values() if v["retorno"] is not None and v["retorno"] > 0)
            validos = [v["retorno"] for v in por_acao.values() if v["retorno"] is not None]
            pontos.append({
                "params": params,
                "objetivos_treino": p["objetivos"],
                "teste_5": mt,
                "principal_20": {
                    "positivos": pos, "n": len(validos),
                    "media": (sum(validos) / len(validos)) if validos else None,
                    "mediana": sorted(validos)[len(validos) // 2] if validos else None,
                    "min": min(validos) if validos else None,
                    "max": max(validos) if validos else None,
                    "por_acao": por_acao,
                },
            })
            print(f"  params={params} | teste5={mt['retorno'] if mt['retorno'] is not None else mt['status']} "
                  f"| principal20 pos={pos}/{len(validos)} "
                  f"media={sum(validos)/len(validos)*100 if validos else 0:.2f}%", flush=True)

        validos_teste = [x["teste_5"]["retorno"] for x in pontos
                         if x["teste_5"]["retorno"] is not None]
        saida["estrategias"].append({
            "estrategia": nome,
            "n_pontos": len(pontos),
            "teste_5_media": (sum(validos_teste) / len(validos_teste)) if validos_teste else None,
            "pontos": pontos,
        })

    out = os.path.join(ROOT, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(saida, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
