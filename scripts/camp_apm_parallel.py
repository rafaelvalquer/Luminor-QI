"""CAMP-APM-B parallelizado — comparacao politicas de gestao com MESMOS sinais.

Para 5 ativos (ITUB4, PETR4, VALE3, WEGE3, BBAS3), compara politicas de gestao:
baseline (sem gestao), scale-out 50% (3%/6%), trailing 5%, trailing+breakeven,
recovery. Executa via orquestrador (workers=16) usando MotorExecucao (gestor=).
Isola o efeito da gestao (mesmos sinais/dados/custos/periodo).

Saida: reports/research/apm/SCALE_OUT_RESULTS.md + apm_parallel.json
"""
from __future__ import annotations

import argparse
import os
import sys
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.research.orquestrador_paralelo import run_orquestrado
from core.research.tarefas_exemplo import avaliar_politica_apm


def _caminho(ativo, ini, fim):
    cs = carregar_candles(ativo, ini, fim)
    if not cs:
        return None
    return [float(c.fechamento) for c in cs]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/apm")
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="ITUB4,PETR4,VALE3,WEGE3,BBAS3")
    ap.add_argument("--workers", type=int, default=16)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ativos = [a.strip() for a in args.ativos.split(",")]
    # politicas (hipoteses; percentuais nao definitivos)
    politicas = {
        "baseline_sem_gestao": {},
        "scaleout_50_3_6": {"scale_out": {"alvos": [0.03, 0.06], "percentuais": [0.5, 0.5]}},
        "trailing_5": {"trailing": {"distancia": 0.05, "ativapor_ganho": 0.0}},
        "trailing_breakeven": {"trailing": {"distancia": 0.05, "ativapor_ganho": 0.0},
                            "breakeven": {"ativapor_ganho": 0.05, "incluir_custos": True}},
        "recovery_50": {"recovery": {"alvos": [0.5, 1.0]}},
    }
    # monta tarefas (ativo, politica)
    tarefas = []
    meta = {}
    for ativo in ativos:
        cam = _caminho(ativo, args.ini, args.fim)
        if not cam:
            continue
        for pnome, ppol in politicas.items():
            x = {"caminho": cam, "politica": ppol, "capital": 100_000.0}
            t = __import__("core.research.orquestrador_paralelo", fromlist=["Tarefa"]).Tarefa(
                x, avaliar_politica_apm, meta={"ativo": ativo, "politica": pnome})
            tarefas.append(t)
            meta[t.tarefa_id] = {"ativo": ativo, "politica": pnome}

    print(f"tarefas: {len(tarefas)}; workers={args.workers}")
    out = run_orquestrado(tarefas, n_workers=args.workers, worker_budget=16)
    print(f"ok={out['metricas']['n_ok']} falhas={len(out['falhas'])} tempo={out['metricas']['tempo_total_s']}s")

    # agrega por politica (media across ativos)
    from collections import defaultdict
    agg = defaultdict(list)
    for tid, res in out["resultados"].items():
        m = meta.get(tid, {})
        if res is None:
            continue
        agg[m.get("politica")].append(res)
    linhas = ["# SCALE_OUT_RESULTS.md — CAMP-APM-B (comparacao politicas, paralelo)\n",
              f"Periodo {args.ini}-{args.fim}; capital 100k; custos 0 (triage); MotorExecucao com gestor=.",
              "Sinal: sempre long (entrada unica). Isolamento = mesma entrada/dados/custos;",
              "varia apenas a politica de gestao. Percentuais sao HIPOTESES, nao definitivos.\n",
              "| politica | ativos | acc medio | reconciliados | vendas parciais (total) |",
              "|---|---|---|---|---|"]
    resumo = {}
    for pnome, rs in sorted(agg.items()):
        accs = [r["acc"] for r in rs if "acc" in r]
        rec = sum(1 for r in rs if r.get("reconciliado"))
        parcial = sum(r.get("n_vendas_parciais", 0) for r in rs)
        media = sum(accs) / len(accs) if accs else 0.0
        resumo[pnome] = {"n_ativos": len(rs), "acc_medio": media,
                       "reconciliados": rec, "vendas_parciais": parcial}
        linhas.append(f"| {pnome} | {len(rs)} | {media:+.4f} | {rec}/{len(rs)} | {parcial} |")
    with open(os.path.join(args.out, "SCALE_OUT_RESULTS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    with open(os.path.join(args.out, "apm_parallel.json"), "w", encoding="utf-8") as f:
        json.dump({"resumo": resumo, "metricas": out["metricas"],
                  "falhas": out["falhas"]}, f, ensure_ascii=False, indent=2, default=str)
    print("\nResumo por politica (acc medio across ativos):")
    for pnome, r in sorted(resumo.items()):
        print(f"  {pnome:24s} acc={r['acc_medio']:+.4f} rec={r['reconciliados']}/{r['n_ativos']} parcial={r['vendas_parciais']}")
    print(f"\n-> {args.out}/SCALE_OUT_RESULTS.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
