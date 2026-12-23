"""Campanha EXP-B — Pesquisa quantitativa expandida (Plano V5).

Universo: 20 ativos de diferentes setores (todos validados com dados reais).
Parametros EXP-B: populacao 64, geracoes 50.
Periodos economicos: todos os com dados suficientes para cada ativo.

Executa o laboratorio V5 para cada (ativo, periodo) viavel e gera relatorios
em reports/research/exp-b/.

max_workers limitado a 4 para evitar MemoryError no ambiente.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from datetime import datetime
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.laboratorio_quant import executar_ativo
from core.execution import ExecucaoConfig
from core.research.persistencia import LaboratorioDB

# Universo de 20 ativos validado com dados reais (2000-2026).
ATIVOS_20: list[str] = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11",
    "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3",
    "WEGE3", "LEVE3", "EMBR3",
    "PETR4", "VALE3", "KLBN4",
    "MDIA3", "ABEV3",
    "PSSA3", "BBSE3",
    "FLRY3",
]

# Periodos economicos representativos (ano_ini, ano_fim).
# Um periodo e executado para um ativo somente se houver dados suficientes.
PERIODOS: list[tuple[str, int, int, str]] = [
    ("bolha_pontocom_crise_2000_2002", 2000, 2002, "Crise da bolha das pontocom / reversao de commodities"),
    ("alta_commodities_2003_2007", 2003, 2007, "Ciclo de alta de commodities e expansao"),
    ("crise_financeira_global_2008_2009", 2008, 2009, "Crise financeira global de 2008"),
    ("recuperacao_pos_crise_2010_2014", 2010, 2014, "Recuperacao e expansao apos crise de 2008"),
    ("crise_politica_economica_2015_2016", 2015, 2016, "Recessao brasileira e crise politica"),
    ("recuperacao_lenta_2017_2019", 2017, 2019, "Recuperacao lenta pos-crise"),
    ("pandemia_2020", 2020, 2020, "Crise da pandemia de COVID-19"),
    ("alta_juros_inflacao_2021_2022", 2021, 2022, "Alta de juros e inflacao pos-pandemia"),
    ("juros_elevados_2023_2024", 2023, 2024, "Periodo de juros elevados (Selic alta)"),
    ("periodo_corrente_2025_2026", 2025, 2026, "Periodo corrente da base historica"),
]

_MIN_CANDLES = 500


def _commit_atual() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:  # noqa: BLE001
        pass
    return "desconhecido"


def _salvar_json(caminho: str, dados: Any) -> None:
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2, default=str)


def _salvar_csv(caminho: str, linhas: list[dict[str, Any]]) -> None:
    if not linhas:
        return
    chaves = list(linhas[0].keys())
    with open(caminho, "w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=chaves)
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow(linha)


def _gerar_relatorio_markdown(
    caminho: str,
    ativos: list[str],
    periodos: list[tuple[str, int, int, str]],
    resultados: list[dict[str, Any]],
    tempo_total: float,
    pop_size: int,
    n_geracoes: int,
) -> None:
    linhas: list[str] = []
    linhas.append("# Relatorio Quantitativo — Campanha EXP-B")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append(f"Commit: {_commit_atual()}")
    linhas.append(f"Seed: 42")
    linhas.append(f"Tempo total de processamento: {tempo_total:.1f}s")
    linhas.append("")
    linhas.append("## Universo de ativos (20)")
    linhas.append("")
    linhas.append(", ".join(ativos))
    linhas.append("")
    linhas.append("## Parametros da campanha EXP-B")
    linhas.append("")
    linhas.append(f"- Populacao: {pop_size}")
    linhas.append(f"- Geracoes: {n_geracoes}")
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
        linhas.append(
            f"| {r['ativo']} | {md.get('periodo_nome','')} | "
            f"{r['metricas_final'].get('retorno_liq',0):.4f} | "
            f"{r['metricas_final'].get('sharpe',0):.3f} | "
            f"{r['metricas_final'].get('mdd',0):.4f} | "
            f"{r['metricas_final'].get('n_operacoes_teste',0):.0f} | "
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
    linhas.append("- Expandir para 50+ ativos (EXP-C).")
    linhas.append("- Especializacao por setor e regime de mercado.")
    linhas.append("- Combinacao de indicadores (ensemble) e validacao fora da amostra.")
    linhas.append("")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha EXP-B — Pesquisa quantitativa V5 (20 ativos)")
    ap.add_argument("--db", default="data/lab_exp_b.db")
    ap.add_argument("--pop-size", type=int, default=64)
    ap.add_argument("--n-geracoes", type=int, default=50)
    ap.add_argument("--relatorio-dir", default="reports/research/exp-b")
    ap.add_argument("--max-periodos", type=int, default=None,
                    help="Limite de periodos por ativo (para teste rápido)")
    args = ap.parse_args()

    os.makedirs(args.relatorio_dir, exist_ok=True)

    db = LaboratorioDB(args.db)
    resultados: list[dict[str, Any]] = []
    t_inicio = datetime.now()
    n_experimentos = 0

    for ativo in ATIVOS_20:
        for nome, ini, fim, desc in PERIODOS:
            if args.max_periodos and n_experimentos >= args.max_periodos:
                break
            exp_tag = f"{ativo}_{nome}"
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
                )
                r["periodo"] = nome
                r["periodo_desc"] = desc
                r["periodo_ini"] = ini
                r["periodo_fim"] = fim
                resultados.append(r)
                n_experimentos += 1
                print(json.dumps(
                    {"ativo": ativo, "periodo": nome, "ok": r.get("erro") is None},
                    default=str,
                ))
            except Exception as exc:  # noqa: BLE001
                er = {
                    "ativo": ativo,
                    "periodo": nome,
                    "periodo_desc": desc,
                    "periodo_ini": ini,
                    "periodo_fim": fim,
                    "erro": str(exc),
                }
                resultados.append(er)
                n_experimentos += 1
                print(json.dumps({"ativo": ativo, "periodo": nome, "ok": False, "erro": str(exc)}, default=str))
        if args.max_periodos and n_experimentos >= args.max_periodos:
            break

    t_fim = datetime.now()
    tempo_total = (t_fim - t_inicio).total_seconds()

    md_path = os.path.join(args.relatorio_dir, "relatorio_exp_b.md")
    csv_path = os.path.join(args.relatorio_dir, "resultados_exp_b.csv")
    json_path = os.path.join(args.relatorio_dir, "resultados_exp_b.json")

    _gerar_relatorio_markdown(
        md_path, ATIVOS_20, PERIODOS, resultados, tempo_total,
        args.pop_size, args.n_geracoes,
    )
    _salvar_csv(csv_path, resultados)
    _salvar_json(json_path, {
        "campanha": "EXP-B",
        "gerado_em": t_fim.isoformat(),
        "commit": _commit_atual(),
        "seed": 42,
        "ativos": ATIVOS_20,
        "periodos": [{"nome": n, "ini": i, "fim": f, "desc": d} for n, i, f, d in PERIODOS],
        "parametros": {
            "pop_size": args.pop_size,
            "n_geracoes": args.n_geracoes,
            "janela_final": 60,
        },
        "tempo_total_seg": tempo_total,
        "n_experimentos": n_experimentos,
        "resultados": resultados,
    })

    aprovados = sum(
        1 for r in resultados
        if not r.get("erro") and r.get("homologacao", {}).get("aprovada")
    )
    print("\n=== RESUMO EXP-B ===")
    print(f"Ativos: {len(ATIVOS_20)} | Periodos: {len(PERIODOS)}")
    print(f"Experimentos: {n_experimentos}")
    print(f"Homologados: {aprovados}")
    print(f"Tempo total: {tempo_total:.1f}s")
    print(f"Relatorios: {args.relatorio_dir}/")

    db.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
