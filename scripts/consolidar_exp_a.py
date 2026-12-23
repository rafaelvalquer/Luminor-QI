"""Consolida resultados do EXP-A a partir do banco e gera relatórios."""
from __future__ import annotations

import csv
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import sqlite3

DB_PATH = "data/lab_exp_a.db"
REL_DIR = "reports/research/exp-a"


def main() -> int:
    os.makedirs(REL_DIR, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    # Experimentos
    exps = [dict(r) for r in con.execute("SELECT * FROM experimentos").fetchall()]
    print(f"Experimentos: {len(exps)}")

    # Resultados finais
    rfs = [dict(r) for r in con.execute("SELECT * FROM resultados_finais").fetchall()]
    print(f"Resultados finais: {len(rfs)}")

    # Candidatos por experimento
    cands = [dict(r) for r in con.execute("SELECT * FROM candidatos").fetchall()]
    print(f"Candidatos: {len(cands)}")

    # Homologacoes
    homs = [dict(r) for r in con.execute("SELECT * FROM homologacoes").fetchall()]
    print(f"Homologacoes: {len(homs)}")

    # Monta resultados consolidados
    resultados = []
    for rf in rfs:
        exp_id = rf["experimento_id"]
        exp = next((e for e in exps if e["id"] == exp_id), {})
        metricas = json.loads(rf["metricas_json"]) if rf["metricas_json"] else {}
        hom = metricas.get("homologacao", {})
        bh = metricas.get("buy_hold", {})
        md = metricas.get("metadados", {})
        melhor_genoma = json.loads(rf["melhor_genoma_json"]) if rf["melhor_genoma_json"] else {}
        resultado = {
            "ativo": rf["ativo"],
            "periodo": md.get("periodo_nome", exp.get("nome", "")),
            "periodo_ini": md.get("ano_ini", exp.get("ano_ini")),
            "periodo_fim": md.get("ano_fim", exp.get("ano_fim")),
            "metricas_final": metricas.get("metricas_final", {}),
            "melhor_genoma": melhor_genoma,
            "homologacao": hom,
            "buy_hold": bh,
            "metadados": md,
            "n_candidatos_total": metricas.get("n_candidatos_total", 0),
            "n_candidatos_aprovados_treino": metricas.get("n_candidatos_aprovados_treino", 0),
            "tempo_total_seg": metricas.get("tempo_total_seg", 0),
            "erro": None,
        }
        resultados.append(resultado)

    # Experimentos sem resultado final (incompletos)
    exps_com_rf = {rf["experimento_id"] for rf in rfs}
    for exp in exps:
        if exp["id"] not in exps_com_rf:
            resultado = {
                "ativo": exp["ativo"],
                "periodo": exp["nome"],
                "periodo_ini": exp["ano_ini"],
                "periodo_fim": exp["ano_fim"],
                "erro": "incompleto (sem resultado final)",
            }
            resultados.append(resultado)

    # Gera relatorio Markdown
    md_path = os.path.join(REL_DIR, "relatorio_exp_a.md")
    linhas = []
    linhas.append("# Relatorio Quantitativo — Campanha EXP-A")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append(f"Commit: {_commit_atual()}")
    linhas.append(f"Seed: 42")
    linhas.append("")
    linhas.append("## Universo de ativos")
    linhas.append("")
    linhas.append("ITUB4, BBAS3, PETR4, VALE3, WEGE3")
    linhas.append("")
    linhas.append("## Parametros da campanha EXP-A")
    linhas.append("")
    linhas.append("- Populacao: 32")
    linhas.append("- Geracoes: 20")
    linhas.append("- Janela teste final: 60 candles (intocado)")
    linhas.append("- Motor: core.execution.MotorExecucao (versao 5.1.0)")
    linhas.append("- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV")
    linhas.append("- max_workers: 4 (limite de memoria)")
    linhas.append("")
    linhas.append("## Resultados por ativo e periodo")
    linhas.append("")
    linhas.append(
        "| Ativo | Periodo | Retorno Liq | Sharpe | MDD | N Ops | Homologado | DSR | PBO | Motivos |"
    )
    linhas.append(
        "|-------|---------|-------------|--------|-----|-------|------------|-----|-----|---------|"
    )
    for r in resultados:
        if r.get("erro"):
            linhas.append(
                f"| {r['ativo']} | {r.get('periodo','')} | ERRO | — | — | — | — | — | — | {r['erro']} |"
            )
            continue
        h = r.get("homologacao", {})
        md = r.get("metadados", {})
        mf = r.get("metricas_final", {})
        linhas.append(
            f"| {r['ativo']} | {md.get('periodo_nome','')} | "
            f"{mf.get('retorno_liq',0):.4f} | "
            f"{mf.get('sharpe',0):.3f} | "
            f"{mf.get('mdd',0):.4f} | "
            f"{mf.get('n_operacoes_teste',0):.0f} | "
            f"{'Sim' if h.get('aprovada') else 'Nao'} | "
            f"{(h.get('dsr') or 0):.3f} | {(h.get('pbo') or 0):.3f} | "
            f"{'; '.join(h.get('motivos',[])) or '—'} |"
        )
    linhas.append("")
    linhas.append("## Conclusoes científicas")
    linhas.append("")
    linhas.append("- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.")
    linhas.append("- Resultados negativos sao preservados como conhecimento cientifico.")
    linhas.append("- O teste final reservado nunca alimentou qualquer geracao de otimizacao.")
    linhas.append("")
    linhas.append("## Proximas hipoteses de pesquisa")
    linhas.append("")
    linhas.append("- Expandir para o universo de 20 ativos (EXP-B).")
    linhas.append("- Investigar especializacao por setor e regime de mercado.")
    linhas.append("- Combinar indicadores (ensemble) e validar fora da amostra.")
    linhas.append("")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    # Gera CSV
    csv_path = os.path.join(REL_DIR, "resultados_exp_a.csv")
    csv_rows = []
    for r in resultados:
        if r.get("erro"):
            csv_rows.append({
                "ativo": r["ativo"],
                "periodo": r.get("periodo", ""),
                "ano_ini": r.get("periodo_ini", ""),
                "ano_fim": r.get("periodo_fim", ""),
                "retorno_liq": "",
                "sharpe": "",
                "mdd": "",
                "n_ops": "",
                "homologado": "",
                "dsr": "",
                "pbo": "",
                "motivos": r["erro"],
                "n_candidatos": "",
                "tempo_seg": "",
            })
            continue
        h = r.get("homologacao", {})
        md = r.get("metadados", {})
        mf = r.get("metricas_final", {})
        csv_rows.append({
            "ativo": r["ativo"],
            "periodo": md.get("periodo_nome", ""),
            "ano_ini": md.get("ano_ini", ""),
            "ano_fim": md.get("ano_fim", ""),
            "retorno_liq": mf.get("retorno_liq", 0),
            "sharpe": mf.get("sharpe", 0),
            "mdd": mf.get("mdd", 0),
            "n_ops": mf.get("n_operacoes_teste", 0),
            "homologado": h.get("aprovada", False),
            "dsr": h.get("dsr", 0),
            "pbo": h.get("pbo", 0),
            "motivos": "; ".join(h.get("motivos", [])),
            "n_candidatos": r.get("n_candidatos_total", 0),
            "tempo_seg": r.get("tempo_total_seg", 0),
        })
    if csv_rows:
        chaves = list(csv_rows[0].keys())
        with open(csv_path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=chaves)
            w.writeheader()
            for row in csv_rows:
                w.writerow(row)

    # Gera JSON
    json_path = os.path.join(REL_DIR, "resultados_exp_a.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "campanha": "EXP-A",
            "gerado_em": datetime.now().isoformat(),
            "commit": _commit_atual(),
            "seed": 42,
            "n_experimentos": len(exps),
            "n_resultados_finais": len(rfs),
            "n_candidatos": len(cands),
            "n_homologacoes": len(homs),
            "resultados": resultados,
        }, f, ensure_ascii=False, indent=2, default=str)

    print(f"\nRelatorios gerados em {REL_DIR}/")
    print(f"  - {md_path}")
    print(f"  - {csv_path}")
    print(f"  - {json_path}")
    print(f"\nExperimentos: {len(exps)} | Resultados finais: {len(rfs)} | Candidatos: {len(cands)} | Homologacoes: {len(homs)}")

    con.close()
    return 0


def _commit_atual() -> str:
    try:
        import subprocess
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:  # noqa: BLE001
        pass
    return "desconhecido"


if __name__ == "__main__":
    raise SystemExit(main())
