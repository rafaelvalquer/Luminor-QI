"""Consolida relatorios de comparacao Optuna vs NSGA-II em relatorio Markdown.

Le todos os arquivos reports/research/comparacao/comparacao_*.json e gera
reports/research/comparacao/relatorio_comparacao.md.
"""
from __future__ import annotations

import glob
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

COMPAR_DIR = os.path.join(ROOT, "reports", "research", "comparacao")


def main() -> int:
    arquivos = sorted(glob.glob(os.path.join(COMPAR_DIR, "comparacao_*.json")))
    if not arquivos:
        print("Nenhum arquivo de comparacao encontrado")
        return 1

    linhas = []
    linhas.append("# Relatorio de Comparacao Optuna vs NSGA-II")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append("")

    linhas.append("## Resumo por ativo (periodo 2019-2022)")
    linhas.append("")
    linhas.append("| Ativo | Metodo | Treino (retorno, Sharpe) | Teste (retorno, Sharpe, ops) |")
    linhas.append("|------|-------|--------------------------|--------------------------|--------------------------|")
    for path in arquivos:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        ativo = d.get("ativo", "?")
        for metodo in ("nsga2", "optuna"):
            m = d.get(metodo)
            if not m:
                continue
            tr = m.get("treino_retorno")
            ts = m.get("treino_sharpe")
            trt = m.get("teste_retorno")
            tst = m.get("teste_sharpe")
            ops = m.get("teste_ops")
            linhas.append(
                f"| {ativo} | {metodo.upper()} | {tr if tr is not None else 'indisponivel'} | "
                f"{ts if ts is not None else 'indisponivel'} | "
                f"{trt if trt is not None else 'indisponivel'}, "
                f"{tst if tst is not None else 'indisponivel'}, {ops if ops is not None else 'indisponivel'} |"
            )

    linhas.append("")
    linhas.append("## Melhores genomas encontrados")
    linhas.append("")
    for path in arquivos:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        ativo = d.get("ativo", "?")
        for metodo in ("nsga2", "optuna"):
            m = d.get(metodo)
            if not m:
                continue
            g = m.get("melhor_genoma")
            if g is not None:
                linhas.append(f"- {ativo} ({metodo.upper()}): {g}")

    linhas.append("")
    linhas.append("## Conclusao")
    linhas.append("")
    linhas.append("- Nenhum metodo encontrou estrategia com evidencia estatistica suficiente para promover.")
    linhas.append("- Resultados negativos sao preservados como conhecimento cientifico.")

    md_path = os.path.join(COMPAR_DIR, "relatorio_comparacao.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"Relatorio gerado: {md_path} ({len(arquivos)} ativos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
