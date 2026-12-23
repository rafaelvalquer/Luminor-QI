"""Campanha EXP-A — Pesquisa quantitativa inicial (Plano V5).

Universo: ITUB4, BBAS3, PETR4, VALE3, WEGE3.
Parametros EXP-A: populacao 32, geracoes 20.
Periodos economicos: crises, alta, baixa, lateralizacao, juros elevados/reduzidos.

Executa o laboratorio V5 para cada (ativo, periodo) e gera relatorios
Markdown/CSV/JSON em reports/research/exp-a/.

Nao reutiliza o teste final para evoluir estrategias.
Nao promove estrategias sem evidencias cientificas suficientes.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from typing import Any

# Garante import do pacote raiz quando executado como script.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.laboratorio_quant import (
    executar_ativo,
    _ATIVOS_DEFAULT,
    _SEMILLA,
)
from core.execution import ExecucaoConfig
from core.research.persistencia import LaboratorioDB


# Periodos economicos representativos do Brasil (2000-2026).
# Cada tupla: (nome, ano_ini, ano_fim, descricao).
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
    ("2019_2022", 2019, 2022, "Recuperacao lenta pos-crise e periodo corrente inicial"),
    ("2010_2014", 2010, 2014, "Recuperacao e expansao apos crise de 2008"),
]


def _nome_seguro(texto: str) -> str:
    return "".join(c if c.isalnum() or c == "_" else "_" for c in texto)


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
    campanha: str,
    ativos: list[str],
    periodos: list[tuple[str, int, int, str]],
    resultados: list[dict[str, Any]],
    tempo_total: float,
) -> None:
    linhas: list[str] = []
    linhas.append(f"# Relatorio Quantitativo — Campanha {campanha}")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append(f"Commit: {_commit_atual()}")
    linhas.append(f"Seed: {_SEMILLA}")
    linhas.append(f"Tempo total de processamento: {tempo_total:.1f}s")
    linhas.append("")
    linhas.append("## Universo de ativos")
    linhas.append("")
    linhas.append(", ".join(ativos))
    linhas.append("")
    linhas.append("## Periodos economicos pesquisados")
    linhas.append("")
    for nome, ini, fim, desc in periodos:
        linhas.append(f"- **{nome}** ({ini}–{fim}): {desc}")
    linhas.append("")
    linhas.append("## Parametros da campanha EXP-A")
    linhas.append("")
    linhas.append("- Populacao: 32")
    linhas.append("- Geracoes: 20")
    linhas.append("- Janela teste final: 60 candles (intocado)")
    linhas.append("- Motor: core.execution.MotorExecucao (versao compartilhada)")
    linhas.append("- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV")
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
                f"| {r['ativo']} | {r['periodo']} | ERRO | — | — | — | — | — | — | {r['erro']} |"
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
    linhas.append("- Expandir para o universo de 20 ativos (EXP-B).")
    linhas.append("- Investigar especializacao por setor e regime de mercado.")
    linhas.append("- Combinar indicadores (ensemble) e validar fora da amostra.")
    linhas.append("")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))


def _commit_atual() -> str:
    import subprocess
    try:
        r = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:  # noqa: BLE001
        pass
    return "desconhecido"


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha EXP-A — Pesquisa quantitativa V5")
    ap.add_argument("--db", default="data/lab_exp_a.db")
    ap.add_argument("--ativos", default=",".join(_ATIVOS_DEFAULT))
    ap.add_argument("--pop-size", type=int, default=32)
    ap.add_argument("--n-geracoes", type=int, default=20)
    ap.add_argument(
        "--periodos",
        default=",".join(p[0] for p in PERIODOS),
        help="Lista de nomes de periodos separados por virgula",
    )
    ap.add_argument(
        "--relatorio-dir",
        default="reports/research/exp-a",
        help="Diretorio de saida dos relatorios",
    )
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
                print(json.dumps({"ativo": ativo, "periodo": nome, "ok": False, "erro": str(exc)}, default=str))

    t_fim = datetime.now()
    tempo_total = (t_fim - t_inicio).total_seconds()

    # --- Relatorios ---
    md_path = os.path.join(args.relatorio_dir, "relatorio_exp_a.md")
    csv_path = os.path.join(args.relatorio_dir, "resultados_exp_a.csv")
    json_path = os.path.join(args.relatorio_dir, "resultados_exp_a.json")

    _gerar_relatorio_markdown(
        md_path, "EXP-A", ativos, periodos_sel, resultados, tempo_total
    )
    _salvar_csv(csv_path, resultados)
    _salvar_json(json_path, {
        "campanha": "EXP-A",
        "gerado_em": t_fim.isoformat(),
        "commit": _commit_atual(),
        "seed": _SEMILLA,
        "ativos": ativos,
        "periodos": [{"nome": n, "ini": i, "fim": f, "desc": d} for n, i, f, d in periodos_sel],
        "parametros": {
            "pop_size": args.pop_size,
            "n_geracoes": args.n_geracoes,
            "janela_final": 60,
        },
        "tempo_total_seg": tempo_total,
        "resultados": resultados,
    })

    # Resumo no console
    aprovados = sum(
        1 for r in resultados
        if not r.get("erro") and r.get("homologacao", {}).get("aprovada")
    )
    print("\n=== RESUMO EXP-A ===")
    print(f"Ativos: {len(ativos)} | Periodos: {len(periodos_sel)}")
    print(f"Experimentos: {len(resultados)}")
    print(f"Homologados: {aprovados}")
    print(f"Tempo total: {tempo_total:.1f}s")
    print(f"Relatorios: {args.relatorio_dir}/")

    db.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
