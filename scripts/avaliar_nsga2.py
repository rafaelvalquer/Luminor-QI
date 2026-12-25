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
from scripts.camp_pts_motor import carregar_series_warmup
from scripts.camp_pts_optima import _turtle_valido
from scripts.camp_pts_nsga2 import (ATIVOS_5, ESTRATEGIAS_LISTA, TREINO, TESTE,
                                   _executar_full)
from scripts.camp_pts_por_acao_20 import ATIVOS_20
from core.execution.engine import ExecucaoConfig
from core.macro.cdi import cdi_acumulado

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
    ap.add_argument("--max-pontos", type=int, default=8)
    args = ap.parse_args()

    with open(args.nsga2, encoding="utf-8") as f:
        dados = json.load(f)

    series_teste, ini_teste = carregar_series_warmup(ATIVOS_5, 2025, 2026, warmup_dias=250)
    series_20, ini_principal = carregar_series_warmup(ATIVOS_20, 2021, 2026, warmup_dias=250)
    cdi_te, dias_te = cdi_acumulado(*TESTE)
    cdi_principal, dias_pr = cdi_acumulado(2021, 2026)
    print(f"Teste 5 ativos: {len(series_teste)} (warmup ate {ini_teste}) | "
          f"20 ativos: {len(series_20)} (warmup ate {ini_principal}) | "
          f"CDI teste acumulado: {cdi_te:.4%} ({dias_te} dias) | "
          f"CDI principal acumulado: {cdi_principal:.4%} ({dias_pr} dias)", flush=True)

    saida = {"gerado_por": "scripts/avaliar_nsga2.py", "teste": list(TESTE),
             "cdi_teste_acumulado": cdi_te, "cdi_principal_acumulado": cdi_principal,
             "estrategias": []}

    for bloco in dados:
        nome = bloco["estrategia"]
        if nome not in ESTRATEGIAS_LISTA:
            continue
        print(f"\n=== {nome} ===", flush=True)
        pontos = []
        vistos = set()
        candidatos = []
        for p in bloco["frente_pareto"]:
            obj = p["objetivos"]
            if any(v < -900 for v in obj.values()):
                continue
            if nome == "turtle_trading" and not _turtle_valido(
                p["params"]["fast"], p["params"]["slow"]
            ):
                continue
            chave = tuple(sorted((k, round(float(v), 12)) for k, v in p["params"].items()))
            if chave in vistos:
                continue
            vistos.add(chave)
            candidatos.append((obj["excesso_cdi_treino"], p))
        candidatos.sort(key=lambda x: -x[0])
        for _, p in candidatos[:args.max_pontos]:
            params = p["params"]
            rt = _executar_full(series_teste, nome, params, CFG, data_inicio=ini_teste)
            mt = _metrics(rt)
            if mt["retorno"] is not None:
                mt["excesso_vs_cdi"] = mt["retorno"] - cdi_te
            por_acao = {}
            for ticker in series_20:
                r = _executar_full({ticker: series_20[ticker]}, nome, params, CFG,
                                   data_inicio=ini_principal)
                m = _metrics(r)
                if m["retorno"] is not None:
                    m["excesso_vs_cdi"] = m["retorno"] - cdi_principal
                por_acao[ticker] = m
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
