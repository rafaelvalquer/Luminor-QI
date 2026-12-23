"""Campanha EXP-B — Pesquisa quantitativa expandida (Plano V5).

Universo: 20 ativos validados (ITUB4, BBAS3, BBDC4, SANB11, TAEE4, EGIE3,
CPFE3, SAPR4, SBSP3, WEGE3, LEVE3, EMBR3, PETR4, VALE3, KLBN4, MDIA3,
ABEV3, PSSA3, BBSE3, FLRY3).

Parametros EXP-B: populacao 64, geracoes 50, paciencia 8.
Periodos economicos: crises, alta, baixa, lateralizacao, juros elevados/reduzidos.
Historico anterior (desde 2000) e usado para treinamento/aquecimento quando o
periodo e curto, sem acessar dados futuros.

Executa o laboratorio V5 para cada (ativo, periodo) e gera relatorios
Markdown/CSV/JSON em reports/research/exp-b/.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.laboratorio_quant import (
    executar_ativo,
    _SEMILLA,
)
from core.execution import ExecucaoConfig
from core.research.persistencia import LaboratorioDB

_ATIVOS_EXP_B = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

PERIODOS: list[tuple[str, int, int, str]] = [
    ("2019_2022", 2019, 2022, "Recuperacao lenta pos-crise e periodo corrente inicial"),
    ("2010_2014", 2010, 2014, "Recuperacao e expansao apos crise de 2008"),
    ("pandemia_2020", 2020, 2020, "Crise da pandemia de COVID-19"),
]


def _commit_atual() -> str:
    import subprocess
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:
        pass
    return "desconhecido"


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha EXP-B — Pesquisa quantitativa V5")
    ap.add_argument("--db", default="data/lab_exp_b.db")
    ap.add_argument("--ativos", default=",".join(_ATIVOS_EXP_B))
    ap.add_argument("--pop-size", type=int, default=64)
    ap.add_argument("--n-geracoes", type=int, default=50)
    ap.add_argument("--paciencia", type=int, default=8)
    ap.add_argument("--historico-ini", type=int, default=2000)
    ap.add_argument(
        "--periodos",
        default=",".join(p[0] for p in PERIODOS),
        help="Lista de nomes de periodos separados por virgula",
    )
    ap.add_argument("--relatorio-dir", default="reports/research/exp-b", help="Diretorio de saida")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    nomes_periodos = [p.strip() for p in args.periodos.split(",") if p.strip()]
    periodo_map = {p[0]: p for p in PERIODOS}
    periodos_sel = [periodo_map[n] for n in nomes_periodos if n in periodo_map]

    if not periodos_sel:
        print("Nenhum periodo valido selecionado.")
        return 1

    os.makedirs(args.relatorio_dir, exist_ok=True)
    db = LaboratorioDB(args.db)
    resultados: list[dict[str, Any]] = []
    t_inicio = datetime.now()

    for ativo in ativos:
        for nome, ini, fim, desc in periodos_sel:
            print(json.dumps({"ativo": ativo, "periodo": nome, "status": "iniciado"}, default=str))
            try:
                r = executar_ativo(
                    db,
                    ativo,
                    cfg=ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0),
                    pop_size=args.pop_size,
                    n_geracoes=args.n_geracoes,
                    ano_ini=ini,
                    ano_fim=fim,
                    janela_final=60,
                    historico_inicio=args.historico_ini,
                    paciencia=args.paciencia,
                )
                r["periodo"] = nome
                r["periodo_desc"] = desc
                r["periodo_ini"] = ini
                r["periodo_fim"] = fim
                resultados.append(r)
                print(json.dumps({"ativo": ativo, "periodo": nome, "ok": r.get("erro") is None}, default=str))
            except Exception as exc:
                er = {"ativo": ativo, "periodo": nome, "periodo_desc": desc, "periodo_ini": ini, "periodo_fim": fim, "erro": str(exc)}
                resultados.append(er)
                print(json.dumps({"ativo": ativo, "periodo": nome, "ok": False, "erro": str(exc)}, default=str))

    t_fim = datetime.now()
    tempo_total = (t_fim - t_inicio).total_seconds()

    json_path = os.path.join(args.relatorio_dir, "resultados_exp_b.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "EXP-B", "gerado_em": t_fim.isoformat(), "commit": _commit_atual(), "seed": _SEMILLA, "ativos": ativos, "periodos": [{"nome": n, "ini": i, "fim": f, "desc": d} for n, i, f, d in periodos_sel], "parametros": {"pop_size": args.pop_size, "n_geracoes": args.n_geracoes, "paciencia": args.paciencia, "historico_ini": args.historico_ini}, "tempo_total_seg": tempo_total, "resultados": resultados}, f, ensure_ascii=False, indent=2, default=str)

    aprovados = sum(1 for r in resultados if not r.get("erro") and r.get("homologacao", {}).get("aprovada"))
    print("\n=== RESUMO EXP-B ===")
    print(f"Ativos: {len(ativos)} | Periodos: {len(periodos_sel)}")
    print(f"Experimentos: {len(resultados)}")
    print(f"Homologados: {aprovados}")
    print(f"Tempo total: {tempo_total:.1f}s")
    print(f"Relatorios: {args.relatorio_dir}/")

    db.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())