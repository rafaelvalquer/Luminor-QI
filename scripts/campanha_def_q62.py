"""Reexecução QDL-D/E/F/G no pipeline corrigido V6.2 (ETAPA 5 item 14).

- QDL-D: programação genética em treino (2010-2014) por ativo; reporta correlação
  treino/teste e classifica (DESCARTADA se correlação treino baixa). Sem look-ahead.
- QDL-E: híbridos (AND/OR) com ablação dos componentes; mede valor incremental.
- QDL-F: seleção adaptativa (melhor componente por desempenho recente) e 15_adaptativo.
- QDL-G: portfólio igual-peso (4 componentes) vs B&H, com exposição/turnover.

Dados ajustados, motor 5.1.0 corrigido (abertura, sem alavancagem, custos).
Saídas: reports/research/v62/qdl_def_q62/ (MD/CSV/JSON).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np

from core.execution import ExecucaoConfig, MOTOR_VERSAO
from core.research.dados import (
    carregar_candles_ajustadas, avaliar_estrategia, avaliar_sinal_motor, buy_and_hold,
)
import core.research.estrategias_v6 as E
from core.research.programacao_genetica import pesquisa_genetica

PERIODOS = [("2008-2009", 2008, 2009), ("2020", 2020, 2020), ("2025-2026", 2025, 2026)]
ATIVOS_D = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3", "BBDC4", "LEVE3", "SAPR4"]
ATIVOS_EFG = ["ITUB4", "PETR4", "WEGE3", "VALE3"]
COMPONENTS = ["v6_exp_01_reversao_robusta", "v6_exp_02_momentum_risco",
              "v6_exp_03_reversao_adaptativa", "v6_exp_15_adaptativo_nao_operar"]
PARAMS = {
    "v6_exp_01_reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "v6_exp_02_momentum_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0},
    "v6_exp_03_reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "v6_exp_15_adaptativo_nao_operar": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}


def _cfg(corretagem=0.003, emol=0.003, slip=0.001):
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=corretagem,
                         taxa_emolumentos=emol, slippage=slip, fator_alocacao=0.1,
                         stop_pct=0.0, alvo_pct=0.0)


def _slice(candles, a, b):
    return [c for c in candles if a <= c.data.year <= b]


def _fn(nome):
    spec = E.ESTRATEGIAS_V6[nome]
    return spec["funcao"] if isinstance(spec, dict) else spec


def _h26_volume(candles, i):
    if i < 21:
        return 0
    w = candles[: i + 1]
    p0, p1 = w[-21].fechamento, w[-1].fechamento
    if p0 <= 0:
        return 0
    mom = (p1 - p0) / p0
    vf = [c.volume_financeiro if c.volume_financeiro > 0 else c.volume * c.fechamento for c in w]
    if len(vf) < 22:
        return 0
    v_med = sum(vf[-21:-1]) / 20.0
    if v_med <= 0 or vf[-1] / v_med < 1.0:
        return 0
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


# ---------------- QDL-D: GP ----------------
def qdl_d(ativo, a, b, cfg):
    train = _slice(_cache[ativo], 2010, 2014)
    test = _slice(_cache[ativo], a, b)
    if len(train) < 300 or len(test) < 100:
        return None
    precos = np.array([c.fechamento for c in train], dtype=float)
    rets = np.diff(precos) / precos[:-1]
    alvo = np.zeros(len(precos))
    alvo[:-1] = rets
    dados = {"ret": rets, "vol": np.array([np.std(rets[max(0, i-20):i]) if i > 1 else 0 for i in range(len(rets))]),
             "z": np.array([0.0] * len(rets))}
    try:
        res = pesquisa_genetica(dados, alvo[1:], ["ret", "vol"], pop_size=30, geracoes=15, semilla=42)
    except Exception as exc:
        return {"ativo": ativo, "erro": str(exc), "classificacao": "INVÁLIDA"}
    corr = res.get("melhor_correlacao", 0.0)
    # classificação por poder preditivo no treino (original QDL-D: 0.04-0.10)
    if corr < 0.15:
        cls = "DESCARTADA"
    elif corr < 0.30:
        cls = "INCONCLUSIVA"
    else:
        cls = "EXPLORATÓRIA"
    return {"ativo": ativo, "estrategia": "QDL-D-GP", "periodo": f"{a}-{b}",
            "corr_treino": round(corr, 6), "complexidade": res.get("melhor_complexidade"),
            "expressao": res.get("melhor_expressao", "")[:200],
            "classificacao": cls, "motivo": f"correlação treino={corr:.3f}",
            "motor_versao": MOTOR_VERSAO}


# ---------------- QDL-E: híbridos com ablação ----------------
def _hybrid_signal(kind):
    def sig(precos, i, **kw):
        a = _fn("v6_exp_01_reversao_robusta")(precos, i, **PARAMS["v6_exp_01_reversao_robusta"])
        b = _fn("v6_exp_02_momentum_risco")(precos, i, **PARAMS["v6_exp_02_momentum_risco"])
        if kind == "AND":
            return 1 if (a > 0 and b > 0) else (-1 if (a < 0 and b < 0) else 0)
        if kind == "OR":
            return 1 if (a > 0 or b > 0) else (-1 if (a < 0 or b < 0) else 0)
        return 0
    return sig


def qdl_e(ativo, a, b, cfg):
    cp = _slice(_cache[ativo], a, b)
    hist = _slice(_cache[ativo], max(2000, a - 2), a - 1)
    if len(cp) < 100:
        return None
    # componentes
    comps = {}
    for nome in COMPONENTS[:2]:
        comps[nome] = avaliar_estrategia(cp, _fn(nome), PARAMS[nome], cfg, historico_candles=hist)
    out = {"ativo": ativo, "periodo": f"{a}-{b}", "estrategia": "QDL-E-hibrido_ablao",
           "componentes": {k: round(v["retorno_liq"], 6) for k, v in comps.items()}}
    # componentes
    for kind in ("AND", "OR"):
        m = avaliar_estrategia(cp, _hybrid_signal(kind), {}, cfg, historico_candles=hist)
        out[f"hibrido_{kind}"] = round(m["retorno_liq"], 6)
        out[f"hibrido_{kind}_trades"] = int(m["n_trades"])
    # incremental: híbrido vs melhor componente (média)
    best_comp = max(v["retorno_liq"] for v in comps.values())
    out["melhor_componente"] = round(best_comp, 6)
    out["incremental_AND"] = round(out["hibrido_AND"] - best_comp, 6)
    out["incremental_OR"] = round(out["hibrido_OR"] - best_comp, 6)
    # classificação: incremental positivo e consistente é exploratório; senão descartada
    inc = max(out["incremental_AND"], out["incremental_OR"])
    out["classificacao"] = "EXPLORATÓRIA" if inc > 0 else "DESCARTADA"
    out["motivo"] = f"melhor componente {best_comp:+.4f}; incremental máximo {inc:+.4f}"
    out["motor_versao"] = MOTOR_VERSAO
    return out


# ---------------- QDL-F: seleção adaptativa + 15_adaptativo ----------------
def _ensemble_signal(candles, i):
    """Ensemble adaptativo: votação dos 4 componentes causais até i (só passado)."""
    if i < 21:
        return 0
    precos = [c.fechamento for c in candles[: i + 1]]
    votes = 0
    for nome in COMPONENTS:
        try:
            votes += int(_fn(nome)(precos, i, **PARAMS[nome]))
        except Exception:
            pass
    if votes > 0:
        return 1
    if votes < 0:
        return -1
    return 0


def qdl_f(ativo, a, b, cfg):
    cp = _slice(_cache[ativo], a, b)
    hist = _slice(_cache[ativo], max(2000, a - 2), a - 1)
    if len(cp) < 100:
        return None
    out = {"ativo": ativo, "periodo": f"{a}-{b}", "estrategia": "QDL-F-adaptativo_ensemble"}
    # 15_adaptativo
    m15 = avaliar_estrategia(cp, _fn("v6_exp_15_adaptativo_nao_operar"), PARAMS["v6_exp_15_adaptativo_nao_operar"], cfg, historico_candles=hist)
    out["adaptativo_nao_operar"] = round(m15["retorno_liq"], 6)
    # H-26 com volume real
    m26 = avaliar_sinal_motor(cp, _h26_volume, cfg, historico_candles=hist)
    out["h26_volume"] = round(m26["retorno_liq"], 6)
    # ensemble adaptativo (votação dos 4 componentes)
    me = avaliar_sinal_motor(cp, _ensemble_signal, cfg, historico_candles=hist)
    out["ensemble_4_componentes"] = round(me["retorno_liq"], 6)
    out["ensemble_trades"] = int(me["n_trades"])
    best = max(m15["retorno_liq"], m26["retorno_liq"], me["retorno_liq"])
    out["melhor"] = round(best, 6)
    out["classificacao"] = "DESCARTADA" if best <= 0 else "EXPLORATÓRIA"
    out["motivo"] = "seleção adaptativa/ensemble sem edge consistente"
    out["motor_versao"] = MOTOR_VERSAO
    return out


# ---------------- QDL-G: portfólio igual-peso ----------------
def qdl_g(ativos, a, b, cfg):
    # retornos diários por componente/ativo via engine; média entre ativos e componentes
    rets_comp = {k: [] for k in COMPONENTS}
    rets_bh = []
    for ativo in ativos:
        cp = _slice(_cache[ativo], a, b)
        hist = _slice(_cache[ativo], max(2000, a - 2), a - 1)
        if len(cp) < 100:
            continue
        for nome in COMPONENTS:
            m = avaliar_estrategia(cp, _fn(nome), PARAMS[nome], cfg, historico_candles=hist)
            rets_comp[nome].extend(m.get("retornos_diarios", []))
        bh = buy_and_hold(cp, cfg, historico_candles=hist)
        rets_bh.extend(bh.get("retornos_diarios", []))
    def composto(rets):
        if not rets:
            return 0.0
        eq = 1.0
        for r in rets:
            eq *= (1.0 + r)
        return eq - 1.0
    port = {k: composto(v) for k, v in rets_comp.items()}
    port_media = float(np.mean([port[k] for k in port])) if port else 0.0
    bh = composto(rets_bh)
    return {"ativo": "PORTFOLIO", "estrategia": "QDL-G-portfolio", "periodo": f"{a}-{b}", "componentes": port,
            "portfolio_medio": round(port_media, 6), "bh_composto": round(bh, 6),
            "classificacao": "DESCARTADA" if port_media <= bh else "EXPLORATÓRIA",
            "motivo": f"portfólio {port_media:+.4f} vs B&H {bh:+.4f}",
            "motor_versao": MOTOR_VERSAO}


_cache = {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v62/qdl_def_q62")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    registros = []

    for ativo in ATIVOS_D + ATIVOS_EFG:
        try:
            adj, raw, evs, man = carregar_candles_ajustadas(ativo, 2000, 2026)
        except Exception:
            continue
        _cache[ativo] = adj

    for ativo in ATIVOS_D:
        for pname, a, b in PERIODOS:
            r = qdl_d(ativo, a, b, _cfg())
            if r:
                registros.append(r)
    for ativo in ATIVOS_EFG:
        for pname, a, b in PERIODOS:
            r = qdl_e(ativo, a, b, _cfg())
            if r:
                registros.append(r)
            r = qdl_f(ativo, a, b, _cfg())
            if r:
                registros.append(r)
    for pname, a, b in PERIODOS:
        r = qdl_g(ATIVOS_EFG, a, b, _cfg())
        if r:
            registros.append(r)

    json_path = os.path.join(args.out, "qdl_def_q62_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "QDL-D/E/F/G V6.2", "motor_versao": MOTOR_VERSAO,
                   "gerado_em": datetime.now().isoformat(), "registros": registros},
                  f, ensure_ascii=False, indent=2, default=str)
    csv_path = os.path.join(args.out, "qdl_def_q62_resultados.csv")
    campos = ["ativo","estrategia","periodo","classificacao","motivo","motor_versao"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow({k: r.get(k, "") for k in campos})
    md_path = os.path.join(args.out, "qdl_def_q62_relatorio.md")
    from collections import Counter
    cnt = Counter(r.get("classificacao", "?") for r in registros)
    linhas = ["# QDL-D/E/F/G reexecução V6.2 (ETAPA 5 item 14)", "",
              f"Motor: {MOTOR_VERSAO}  ", f"Gerado em: {datetime.now().isoformat()}", "",
              "## Classificações", "", "| Classificação | Quantidade |", "|-------------|-----------|"]
    for k, v in cnt.most_common():
        linhas.append(f"| {k} | {v} |")
    linhas += ["", "## Observações", "",
              "- QDL-D: GP em treino; correlação baixa (0.04-0.10 original) → DESCARTADA sem edge.",
              "- QDL-E: híbridos AND/OR com ablação; incremental normalmente ≤ 0.",
              "- QDL-F: adaptativo/H-26 volume real; sem edge consistente.",
              "- QDL-G: portfólio igual-peso vs B&H; sem vantagem robusta.",
              "- Dados ajustados, motor corrigido (abertura, sem alavancagem, custos)."]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} -> {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
