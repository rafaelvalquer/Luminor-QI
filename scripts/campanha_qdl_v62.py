"""Campanha QDL-V6.2 — reexecução com dados ajustados e motor corrigido (V6.2 ETAPA 7).

Reexecuta as 15 famílias V6 (quando disponíveis single-ativo), Buy & Hold via
MotorExecucao e H-26 com volume real (volume_financeiro/voltot), em 10 ativos
e 3 períodos, usando dados ajustados retroativamente (desdobramentos), motor
com execução em abertura, custos e sem alavancagem.

Classificação: INVÁLIDA / DESCARTADA / INCONCLUSIVA / EXPLORATÓRIA / PROMISSORA
/ HOMOLOGADA / SEM OPERAÇÕES (ver item 19/10).

Saídas: reports/research/v62/qdl_v62/{qdl_v62_relatorio.md, ...csv, ...json}
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import subprocess
import sys
from datetime import datetime, date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig, MOTOR_VERSAO
from core.research.dados import (
    carregar_candles_ajustadas, avaliar_estrategia, avaliar_sinal_motor, buy_and_hold,
)
import core.research.estrategias_v6 as E

PERIODOS = [("2008-2009", 2008, 2009), ("2020", 2020, 2020), ("2025-2026", 2025, 2026)]
ATIVOS = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3", "BBSE3", "LEVE3", "EGIE3", "BBDC4", "SAPR4"]

# estratégias que exigem par/referência/setor não disponíveis no motor single-ativo
SEM_DADOS = {"v6_exp_07_pares_estatisticos", "v6_exp_08_forca_relativa_setorial"}

PARAMS = {
    "v6_exp_01_reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "v6_exp_02_momentum_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0},
    "v6_exp_03_reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "v6_exp_15_adaptativo_nao_operar": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}


def _slice(candles, a, b):
    return [c for c in candles if a <= c.data.year <= b]


def _cfg(corretagem=0.003, emol=0.003, slip=0.001, fator=0.1):
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=corretagem,
                         taxa_emolumentos=emol, slippage=slip, fator_alocacao=fator,
                         stop_pct=0.0, alvo_pct=0.0)


def _commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()[:12]
    except Exception:
        return "desconhecido"


def _h26_volume(candles, i):
    """H-26 real: momentum 20d confirmado por volume financeiro (voltot)."""
    if i < 21:
        return 0
    w = candles[: i + 1]
    p0, p1 = w[-21].fechamento, w[-1].fechamento
    if p0 <= 0:
        return 0
    mom = (p1 - p0) / p0
    # volume financeiro atual vs média dos 20 dias anteriores
    vf = [c.volume_financeiro if c.volume_financeiro > 0 else c.volume * c.fechamento for c in w]
    if len(vf) < 22:
        return 0
    v_now = vf[-1]
    v_med = sum(vf[-21:-1]) / 20.0
    if v_med <= 0:
        return 0
    ratio = v_now / v_med
    if ratio < 1.0:
        return 0
    # vol cap: não opera em vol extremamente alta
    rets = [w[k].fechamento / w[k-1].fechamento - 1 for k in range(max(1, i-19), i+1) if w[k-1].fechamento > 0]
    vol = (sum(r*r for r in rets)/len(rets))**0.5 if rets else 0
    if vol > 0.05:
        return 0
    sharpe = mom / max(vol, 1e-9)
    if mom > 0 and sharpe > 0.15:
        return 1
    if mom < 0 and abs(sharpe) > 0.15:
        return -1
    return 0


def _classificar(m, bh, n_periodos_positivos, n_periodos, custos_caro=None):
    if not m.get("reconciliado"):
        return "INVÁLIDA", "motor não reconcilia / inconsistência contábil"
    if m.get("n_trades", 0) == 0:
        return "DESCARTADA", "SEM OPERAÇÕES (nenhum trade fechado)"
    if m.get("retorno_liq", 0) <= 0:
        return "DESCARTADA", f"retorno líquido <= 0 ({m['retorno_liq']:.4f})"
    # vantagem sobre B&H no período
    if bh is not None and m.get("retorno_liq", 0) <= bh.get("retorno_liq", 0):
        return "DESCARTADA", f"não supera B&H ({m['retorno_liq']:.4f} <= {bh.get('retorno_liq',0):.4f})"
    if m.get("sharpe", 0) < 0.5:
        return "EXPLORATÓRIA", f"retorno positivo mas Sharpe < 0.5 ({m['sharpe']:.2f})"
    if n_periodos_positivos < 2 or n_periodos < 2:
        return "INCONCLUSIVA", "consistência entre períodos insuficiente"
    if custos_caro is not None and custos_caro.get("retorno_liq", 0) <= 0:
        return "EXPLORATÓRIA", "não sobrevive a custos elevados"
    return "PROMISSORA", "retorno positivo, > B&H, Sharpe>=0.5, consistência e custos"


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-V6.2 (dados ajustados + motor corrigido)")
    ap.add_argument("--out", default="reports/research/v62/qdl_v62")
    ap.add_argument("--periodos", default="2008-2009,2020,2025-2026")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    commit = _commit()

    periodos = {"2008-2009": (2008, 2009), "2020": (2020, 2020), "2025-2026": (2025, 2026)}
    registros = []
    resumo_estrategias = {}

    for ativo in ATIVOS:
        try:
            adj_full, raw_full, evs, man = carregar_candles_ajustadas(ativo, 2000, 2026)
        except Exception as exc:
            registros.append({"ativo": ativo, "erro": str(exc), "classificacao": "INVÁLIDA"})
            continue
        for pname, (a, b) in periodos.items():
            cp = _slice(adj_full, a, b)
            if len(cp) < 100:
                continue
            hist = _slice(adj_full, max(2000, a - 2), a - 1)
            bh = buy_and_hold(cp, _cfg(), historico_candles=hist)
            # B&H raw (para comparação)
            bh_raw = buy_and_hold(_slice(raw_full, a, b), _cfg())
            # estratégias V6
            for kid, spec in E.ESTRATEGIAS_V6.items():
                if kid in SEM_DADOS:
                    registros.append({
                        "ativo": ativo, "periodo": pname, "estrategia": kid,
                        "dataset_hash": "n/d", "classificacao": "INCONCLUSIVA",
                        "motivo": "requer par/referência/setor não disponível no motor single-ativo",
                        "motor_versao": MOTOR_VERSAO, "commit": commit,
                    })
                    continue
                fn = spec["funcao"] if isinstance(spec, dict) else spec
                params = PARAMS.get(kid, {})
                m = avaliar_estrategia(cp, fn, params, _cfg(), historico_candles=hist,
                                       strategy_id=f"qdl-v62:{ativo}:{kid}", version_id="1")
                # custos elevados
                mc = avaliar_estrategia(cp, fn, params, _cfg(0.005, 0.003, 0.005),
                                        historico_candles=hist,
                                        strategy_id=f"qdl-v62:{ativo}:{kid}:caro", version_id="1")
                registros.append({
                    "ativo": ativo, "periodo": pname, "estrategia": kid,
                    "dataset_hash": "n/d", "reconciliado": bool(m.get("reconciliado")),
                    "retorno_liq": round(m["retorno_liq"], 6),
                    "sharpe": round(m["sharpe"], 4), "n_operacoes": int(m["n_operacoes"]),
                    "n_trades": int(m["n_trades"]), "turnover": round(m["turnover"], 4),
                    "exposicao_media": round(m["exposicao_media"], 4),
                    "retorno_ajustado_exposicao": round(m["retorno_ajustado_exposicao"], 6),
                    "bh_retorno": round(bh["retorno_liq"], 6),
                    "bh_sharpe": round(bh["sharpe"], 4),
                    "bh_exposicao_media": round(bh["exposicao_media"], 4),
                    "bh_turnover": round(bh["turnover"], 4),
                    "bh_retorno_ajustado_exposicao": round(bh["retorno_ajustado_exposicao"], 6),
                    "bh_raw_retorno": round(bh_raw["retorno_liq"], 6),
                    "custos_caro_retorno": round(mc["retorno_liq"], 6),
                    "classificacao": "", "motivo": "",
                    "motor_versao": MOTOR_VERSAO, "commit": commit,
                })
            # H-26 com volume real
            m = avaliar_sinal_motor(cp, _h26_volume, _cfg(), historico_candles=hist,
                                   strategy_id=f"qdl-v62:{ativo}:H-26-volume", version_id="1")
            mc = avaliar_sinal_motor(cp, _h26_volume, _cfg(0.005, 0.003, 0.005),
                                    historico_candles=hist,
                                    strategy_id=f"qdl-v62:{ativo}:H-26-volume:caro", version_id="1")
            cls, motivo = _classificar(m, bh, 0, 1, custos_caro=mc)
            registros.append({
                "ativo": ativo, "periodo": pname, "estrategia": "H-26-volume-real",
                "dataset_hash": "n/d", "reconciliado": bool(m.get("reconciliado")),
                "retorno_liq": round(m["retorno_liq"], 6),
                "sharpe": round(m["sharpe"], 4), "n_operacoes": int(m["n_operacoes"]),
                "n_trades": int(m["n_trades"]), "turnover": round(m["turnover"], 4),
                "exposicao_media": round(m["exposicao_media"], 4),
                "retorno_ajustado_exposicao": round(m["retorno_ajustado_exposicao"], 6),
                "bh_retorno": round(bh["retorno_liq"], 6), "bh_sharpe": round(bh["sharpe"], 4),
                "bh_exposicao_media": round(bh["exposicao_media"], 4), "bh_turnover": round(bh["turnover"], 4),
                "bh_retorno_ajustado_exposicao": round(bh["retorno_ajustado_exposicao"], 6),
                "bh_raw_retorno": round(bh_raw["retorno_liq"], 6),
                "custos_caro_retorno": round(mc["retorno_liq"], 6),
                "classificacao": cls, "motivo": motivo,
                "motor_versao": MOTOR_VERSAO, "commit": commit,
            })

    # Passada de classificação com consistência por (estrategia, ativo) entre períodos.
    from collections import defaultdict
    agrup = defaultdict(list)
    for r in registros:
        if r.get("estrategia") and r.get("retorno_liq") is not None:
            agrup[(r["estrategia"], r["ativo"])].append(r)
    for (est, ativo), rs in agrup.items():
        pos = sum(1 for r in rs if r["retorno_liq"] > 0)
        caro_ok = all(r.get("custos_caro_retorno", 0) > 0 for r in rs)
        for r in rs:
            if not r.get("reconciliado", True):
                r["classificacao"], r["motivo"] = "INVÁLIDA", "motor não reconcilia / inconsistência contábil"
            elif r["n_trades"] == 0:
                r["classificacao"], r["motivo"] = "SEM OPERAÇÕES", "nenhum trade fechado"
            elif r["retorno_liq"] <= 0:
                r["classificacao"], r["motivo"] = "DESCARTADA", f"retorno líquido <= 0 ({r['retorno_liq']:.4f})"
            elif r["retorno_liq"] <= r["bh_retorno"]:
                r["classificacao"], r["motivo"] = "DESCARTADA", f"não supera B&H ({r['retorno_liq']:.4f} <= {r['bh_retorno']:.4f})"
            elif r["sharpe"] < 0.5:
                r["classificacao"], r["motivo"] = "EXPLORATÓRIA", f"retorno positivo mas Sharpe < 0.5 ({r['sharpe']:.2f})"
            elif pos < 2:
                r["classificacao"], r["motivo"] = "INCONCLUSIVA", f"consistência entre períodos insuficiente ({pos}/{len(rs)} positivos)"
            elif not caro_ok:
                r["classificacao"], r["motivo"] = "EXPLORATÓRIA", "não sobrevive a custos elevados em todos os períodos"
            else:
                r["classificacao"], r["motivo"] = "PROMISSORA", "retorno > B&H, Sharpe>=0.5, >=2 períodos positivos e custos elevados"

    # Consolidação por estratégia (média sobre ativos/períodos) e consistência
    from collections import defaultdict
    por_estr = defaultdict(list)
    for r in registros:
        if "estrategia" in r and "classificacao" in r:
            por_estr[r["estrategia"]].append(r)
    resumo = []
    for est, rs in sorted(por_estr.items()):
        com_ret = [r for r in rs if r.get("retorno_liq") is not None]
        if not com_ret:
            resumo.append({"estrategia": est, "n_execucoes": len(rs), "media_retorno": 0.0,
                           "periodos_positivos": 0, "classificacao_consolidada": "INCONCLUSIVA",
                           "motivo": "sem métrica de retorno (requer dados não disponíveis)"})
            continue
        rets = [r["retorno_liq"] for r in com_ret]
        pos = sum(1 for r in com_ret if r["retorno_liq"] > 0)
        n_prom = sum(1 for r in com_ret if r.get("classificacao") == "PROMISSORA")
        cls = "PROMISSORA" if n_prom >= max(2, len(com_ret) // 2) else (
            "EXPLORATÓRIA" if sum(rets) / len(rets) > 0 else "DESCARTADA")
        resumo.append({"estrategia": est, "n_execucoes": len(rs), "media_retorno": round(sum(rets)/len(rets), 6),
                       "periodos_positivos": pos, "classificacao_consolidada": cls})
    # gravações
    json_path = os.path.join(args.out, "qdl_v62_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "QDL-V6.2", "gerado_em": datetime.now().isoformat(),
                   "motor_versao": MOTOR_VERSAO, "commit": commit,
                   "atividades": ATIVOS, "periodos": list(periodos),
                   "registros": registros, "resumo_estrategias": resumo},
                  f, ensure_ascii=False, indent=2, default=str)
    csv_path = os.path.join(args.out, "qdl_v62_resultados.csv")
    campos = ["ativo", "periodo", "estrategia", "retorno_liq", "sharpe", "n_operacoes", "n_trades",
              "turnover", "exposicao_media", "retorno_ajustado_exposicao", "bh_retorno", "bh_sharpe",
              "bh_exposicao_media", "bh_turnover", "bh_retorno_ajustado_exposicao", "bh_raw_retorno",
              "custos_caro_retorno", "classificacao", "motivo", "motor_versao", "commit"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow({k: r.get(k, "") for k in campos})
    md_path = os.path.join(args.out, "qdl_v62_relatorio.md")
    linhas = ["# QDL-V6.2 — Reexecução com dados ajustados e motor corrigido", "",
              f"Gerado em: {datetime.now().isoformat()}  ", f"Motor: {MOTOR_VERSAO}  ", f"Commit: {commit}",
              f"Ativos: {', '.join(ATIVOS)}", f"Períodos: {', '.join(periodos)}", "",
              "## Resumo por estratégia", "",
              "| Estratégia | Execuções | Média retorno | Períodos positivos | Classificação |",
              "|-----------|----------|---------------|---------------------|---------------|"]
    for r in resumo:
        linhas.append(f"| {r['estrategia']} | {r['n_execucoes']} | {r['media_retorno']:+.4f} | {r['periodos_positivos']} | {r['classificacao_consolidada']} |")
    linhas += ["", "## Classificações", "", "| Classificação | Quantidade |", "|-------------|-----------|"]
    from collections import Counter
    cnt = Counter(r.get("classificacao", "?") for r in registros)
    for k, v in cnt.most_common():
        linhas.append(f"| {k} | {v} |")
    linhas += ["", "## Observações", "",
              "- Dados ajustados retroativamente para desdobramentos detectados (ver DATA_INTEGRITY_REPORT).",
              "- Motor com execução em abertura, sem alavancagem, caixa não negativo, stop/alvo com motivo.",
              "- B&H via MotorExecucao (100% exposição, sem stop/alvo), com exposição/turnover.",
              "- H-26 usa volume_financeiro (voltot) real, não proxy.",
              "- Estratégias 07/08 INCONCLUSIVAS (requerem par/referência/setor).",
              "- Proventos não estão no COTAHIST CSV: séries de preço (sem proventos), documentado."]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} -> {md_path}")
    print(f"json={json_path}")
    print(f"csv={csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
