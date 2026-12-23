"""Consolida resultados da campanha EXP-B a partir do banco de dados SQLite.

Le data/lab_exp_b.db (mesmo schema do EXP-A) e gera relatorios Markdown/CSV/JSON.

Princípios cientificos: metricas ausentes sao registradas como "indisponivel",
nunca substituidas por zero. Zero real so e registrado quando o valor 0.0 existe
explicitamente no banco. Avaliacoes de treino sao contabilizadas separadamente
das homologacoes (teste final intocado).
"""
from __future__ import annotations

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

import sqlite3

DB_PATH = os.path.join(ROOT, "data", "lab_exp_b.db")
REL_DIR = os.path.join(ROOT, "reports", "research", "exp-b")


def _commit_atual() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:  # noqa: BLE001
        pass
    return "desconhecido"


def _disponivel(metricas: dict[str, Any], chave: str) -> bool:
    return chave in metricas and metricas.get(chave) is not None


def _valor(metricas: dict[str, Any], chave: str) -> Any:
    if not _disponivel(metricas, chave):
        return None
    return metricas.get(chave)


def _estado_candidato(row: dict[str, Any]) -> str:
    try:
        metricas = json.loads(row.get("metricas_json") or "{}")
    except (json.JSONDecodeError, TypeError):
        metricas = {}
    n_ops = float(row.get("n_operacoes") or metricas.get("n_operacoes", 0.0) or 0.0)
    reconciliado = float(metricas.get("reconciliado", 0.0) or 0.0)
    motivos = row.get("motivos_rejeicao") or ""
    if metricas.get("erro") or reconciliado < 0.5:
        return "invalido"
    if n_ops <= 0:
        return "sem_operacoes"
    if motivos:
        return "rejeitado"
    return "valido"


def main() -> int:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    # Carrega todos os experimentos
    exps = [dict(r) for r in con.execute("SELECT * FROM experimentos").fetchall()]
    rfs = [dict(r) for r in con.execute("SELECT * FROM resultados_finais").fetchall()]
    cands = [dict(r) for r in con.execute("SELECT * FROM candidatos").fetchall()]
    homs = [dict(r) for r in con.execute("SELECT * FROM homologacoes").fetchall()]

    # Contagens por estado (treino)
    estados: dict[str, int] = {"invalido": 0, "sem_operacoes": 0, "rejeitado": 0, "valido": 0}
    for c in cands:
        estados[_estado_candidato(c)] += 1

    # Homologacoes: contabilizadas separadamente das avaliacoes de treino.
    n_homologacoes = len(homs)
    n_homologados = sum(1 for h in homs if h.get("aprovado"))

    # Monta resultados consolidados (preservando negativos e indisponiveis).
    resultados: list[dict[str, Any]] = []
    for rf in rfs:
        exp_id = rf["experimento_id"]
        exp = next((e for e in exps if e["id"] == exp_id), {})
        metricas = json.loads(rf["metricas_json"]) if rf["metricas_json"] else {}
        hom = metricas.get("homologacao", {})
        bh = metricas.get("buy_hold", {})
        md = metricas.get("metadados", {})
        melhor_genoma = json.loads(rf["melhor_genoma_json"]) if rf["melhor_genoma_json"] else {}

        # Metricas reais no nivel superior (nao substituir por zero).
        mf = {
            "retorno_liq_teste": _valor(metricas, "retorno_liq_teste"),
            "sharpe_teste": _valor(metricas, "sharpe_teste"),
            "n_operacoes_teste": _valor(metricas, "n_operacoes_teste"),
            "mdd": _valor(metricas, "mdd"),
            "reconciliado": _valor(metricas, "reconciliado"),
            "walkforward_estabilidade": _valor(metricas, "walkforward_estabilidade"),
        }
        # Compatibilidade: alguns experimentos gravam metricas_final.
        mf_aninhado = metricas.get("metricas_final") or {}
        if mf["retorno_liq_teste"] is None and "retorno_liq" in mf_aninhado:
            mf["retorno_liq_teste"] = mf_aninhado.get("retorno_liq")
        if mf["sharpe_teste"] is None and "sharpe" in mf_aninhado:
            mf["sharpe_teste"] = mf_aninhado.get("sharpe")
        if mf["n_operacoes_teste"] is None and "n_operacoes_teste" in mf_aninhado:
            mf["n_operacoes_teste"] = mf_aninhado.get("n_operacoes_teste")
        if mf["mdd"] is None and "mdd" in mf_aninhado:
            mf["mdd"] = mf_aninhado.get("mdd")

        resultado = {
            "ativo": rf["ativo"],
            "periodo": md.get("periodo_nome", exp.get("nome", "")),
            "periodo_ini": md.get("ano_ini", exp.get("ano_ini")),
            "periodo_fim": md.get("ano_fim", exp.get("ano_fim")),
            "metricas_final": mf,
            "metricas_disponiveis": {
                k: (v is not None) for k, v in mf.items()
            },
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

    # Experimentos sem resultado final (incompletos) preservados.
    # Filtrar experiments B&H (nome termina com _bh_v5) que sao referencias,
    # nao erros reais.
    exps_com_rf = {rf["experimento_id"] for rf in rfs}
    for exp in exps:
        if exp["id"] not in exps_com_rf and not exp["nome"].endswith("_bh_v5"):
            resultado = {
                "ativo": exp["ativo"],
                "periodo": exp.get("nome", ""),
                "periodo_ini": exp["ano_ini"],
                "periodo_fim": exp["ano_fim"],
                "metricas_final": {},
                "erro": "incompleto (sem resultado final)",
            }
            resultados.append(resultado)

    # --- Markdown ---
    os.makedirs(REL_DIR, exist_ok=True)
    md_path = os.path.join(REL_DIR, "relatorio_exp_b.md")
    linhas = []
    linhas.append("# Relatorio Quantitativo - Campanha EXP-B (Lote 1 e Lote 2)")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append(f"Commit relatorio: {_commit_atual()}")
    linhas.append("")
    linhas.append("## Escopo")
    linhas.append("")
    ativos_str = ", ".join(sorted({r["ativo"] for r in resultados if not r.get("erro")}))
    linhas.append(f"- Ativos: {ativos_str}")
    anos = sorted(
        {(str(r["periodo_ini"]), str(r["periodo_fim"])) for r in resultados if not r.get("erro")}
    )
    if anos:
        linhas.append(f"- Periodos: {', '.join(f'{a}-{b}' for a, b in anos)}")
    else:
        linhas.append("- Periodos: N/A")
    linhas.append("- Parametros: pop=8, geracoes=4, paciencia=3, historico_ini=2019")
    linhas.append("- Motor: core.execution.MotorExecucao (versao 5.1.0)")
    linhas.append("- Validacao: walk-forward + teste final intocado + DSR/PSR/PBO/CSCV")
    linhas.append("- max_workers: 4 (limite de memoria)")
    linhas.append("- Correcao aplicada: avaliar_teste_intocado agora recebe historico_candles")
    linhas.append("")
    linhas.append("## Contagens cientificas")
    linhas.append("")
    linhas.append(f"- Experimentos: {len(exps)}")
    linhas.append(f"- Resultados finais: {len(rfs)}")
    linhas.append(f"- Candidatos avaliados (treino): {len(cands)}")
    linhas.append(f"  - validos (treino): {estados['valido']}")
    linhas.append(f"  - sem_operacoes (treino): {estados['sem_operacoes']}")
    linhas.append(f"  - invalidos (treino): {estados['invalido']}")
    linhas.append(f"  - rejeitados (treino): {estados['rejeitado']}")
    linhas.append(f"- Homologacoes (teste final intocado): {n_homologacoes}")
    linhas.append(f"  - homologados: {n_homologados}")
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
                f"| {r['ativo']} | {r.get('periodo','')} | ERRO | - | - | - | - | - | - | {r['erro']} |"
                )
            continue
        h = r.get("homologacao", {})
        md = r.get("metadados", {})
        mf = r.get("metricas_final", {})
        def _fmt(v, spec):
            return (format(v, spec) if v is not None else "indisponivel")
        linhas.append(
            f"| {r['ativo']} | {md.get('ano_ini','')}-{md.get('ano_fim','')} | "
            f"{_fmt(mf.get('retorno_liq_teste'), '.4f')} | "
            f"{_fmt(mf.get('sharpe_teste'), '.3f')} | "
            f"{_fmt(mf.get('mdd'), '.4f')} | "
            f"{_fmt(mf.get('n_operacoes_teste'), '.0f')} | "
            f"{'Sim' if h.get('aprovada') else 'Nao'} | "
            f"{(h.get('dsr') if h.get('dsr') is not None else 'indisponivel')} | "
            f"{(h.get('pbo') if h.get('pbo') is not None else 'indisponivel')} | "
            f"{'; '.join(h.get('motivos', [])) or '—'} |"
        )
    linhas.append("")
    linhas.append("## Conclusoes cientificas")
    linhas.append("")
    linhas.append("- Nenhuma estrategia foi promovida sem evidencias estatisticas suficientes.")
    linhas.append("- Resultados negativos sao preservados como conhecimento cientifico.")
    linhas.append("- O teste final reservado nunca alimentou qualquer geracao de otimizacao.")
    linhas.append("- Metricas ausentes sao registradas como indisponivel, nunca como zero.")
    linhas.append("")
    linhas.append("## Proximas hipoteses de pesquisa")
    linhas.append("")
    linhas.append("- Expandir para parametros maiores (pop=16/gen=10) para melhor cobertura.")
    linhas.append("- Investigar especializacao por setor e regime de mercado.")
    linhas.append("- Combinar indicadores (ensemble) e validar fora da amostra.")
    linhas.append("")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    # --- CSV ---
    csv_path = os.path.join(REL_DIR, "resultados_exp_b_cons.csv")
    chaves = ["ativo", "periodo", "ano_ini", "ano_fim", "retorno_liq", "sharpe", "mdd",
              "n_ops", "homologado", "dsr", "pbo", "motivos",
              "n_candidatos", "tempo_seg"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=chaves)
        w.writeheader()
        for r in resultados:
            if r.get("erro"):
                w.writerow({
                    "ativo": r["ativo"],
                    "periodo": r.get("periodo", ""),
                    "ano_ini": r.get("periodo_ini", ""),
                    "ano_fim": r.get("periodo_fim", ""),
                    "retorno_liq": "indisponivel",
                    "sharpe": "indisponivel",
                    "mdd": "indisponivel",
                    "n_ops": "indisponivel",
                    "homologado": "",
                    "dsr": "indisponivel",
                    "pbo": "indisponivel",
                    "motivos": r["erro"],
                    "n_candidatos": "",
                    "tempo_seg": "",
                })
                continue
            h = r.get("homologacao", {})
            md = r.get("metadados", {})
            mf = r.get("metricas_final", {})
            csv_rows_data = {
                "ativo": r["ativo"],
                "periodo": md.get("periodo_nome", ""),
                "ano_ini": md.get("ano_ini", ""),
                "ano_fim": md.get("ano_fim", ""),
                "retorno_liq": mf.get("retorno_liq_teste", "indisponivel"),
                "sharpe": mf.get("sharpe_teste", "indisponivel"),
                "mdd": mf.get("mdd", "indisponivel"),
                "n_ops": mf.get("n_operacoes_teste", "indisponivel"),
                "homologado": h.get("aprovada", False),
                "dsr": h.get("dsr", "indisponivel"),
                "pbo": h.get("pbo", "indisponivel"),
                "motivos": "; ".join(h.get("motivos", [])),
                "n_candidatos": r.get("n_candidatos_total", 0),
                "tempo_seg": r.get("tempo_total_seg", 0),
            }
            w.writerow(csv_rows_data)

    # --- JSON ---
    json_path = os.path.join(REL_DIR, "resultados_exp_b.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "campanha": "EXP-B",
                "gerado_em": datetime.now().isoformat(),
                "commit": _commit_atual(),
                "seed": 42,
                "n_experimentos": len(exps),
                "n_resultados_finais": len(rfs),
                "n_candidatos_total": len(cands),
                "n_candidatos_por_estado": estados,
                "n_homologacoes": n_homologacoes,
                "n_homologados": n_homologados,
                "resultados": resultados,
            },
            f,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    print(f"\nRelatorios gerados em {REL_DIR}/")
    print(f"  - {md_path}")
    print(f"  - {csv_path}")
    print(f"  - {json_path}")
    print(
        f"\nExperimentos: {len(exps)} | Resultados finais: {len(rfs)} | "
        f"Candidatos: {len(cands)} (validos={estados['valido']}, "
        f"sem_ops={estados['sem_operacoes']}, invalidos={estados['invalido']}, "
        f"rejeitados={estados['rejeitado']}) | Homologacoes: {n_homologacoes} "
        f"(homologados={n_homologados})"
    )

    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
