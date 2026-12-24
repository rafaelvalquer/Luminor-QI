"""CAMP-FBA — Alocacao dinamica e remuneracao do capital ocioso (ETAPA 3).

Usa painel de precos real (5 ativos, preco bruto) e a Meta Selic (SGS 432, correta)
como REFERENCIA de caixa — explicitamente nao e rendimento recebido (CDI diario
nao confiavel neste ambiente). Cenarios de exposicao (0/25/50/100%) x politica de
caixa (zero, 100% meta, 90% meta) e a funcao de decisao (vantagem/exposicao).
Registra que CDI/Selic efetivo diario e Ibovespa nao sao utilizaveis sem fonte.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.benchmark.cash_allocation import (simular_alocacao, PoliticaCaixa,
    vantagem_esperada, exposicao_desde_vantagem)
from core.macro.client import fetch_sgs


def _painel(ativos, ini, fim):
    serias = {}
    for a in ativos:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        s = pd.Series({c.data: float(c.fechamento) for c in cs}, dtype=float).sort_index()
        if len(s) >= 100:
            serias[a] = s
    return pd.DataFrame(serias).sort_index() if serias else pd.DataFrame()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7/financial")
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="PETR4,VALE3,ITUB4,BBAS3,WEGE3")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    P = _painel([a.strip() for a in args.ativos.split(",")], args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    # referencia de caixa: Meta Selic (432) - % a.a. (NAO e CDI/rendimento recebido)
    try:
        meta = fetch_sgs(432, args.ini, args.fim)
        s_meta = pd.Series({d: float(v) for d, v in meta}).sort_index()
        s_meta.index = pd.to_datetime(s_meta.index)
        # SGS 432 (Meta Selic) esta em percentual (ex.: 13.75 = 13.75% a.a.):
        # converter para fracao decimal para composicao (nao usar 13.75 como 1375%)
        if len(s_meta) and s_meta.abs().max() > 1.0:
            s_meta = s_meta / 100.0
    except Exception:
        s_meta = pd.Series(dtype=float)
    if len(s_meta) == 0:
        print("sem meta Selic; usando taxa caixa 0")
        s_meta = pd.Series(0.0, index=P.index)

    print(f"painel {P.shape[0]}x{P.shape[1]}; meta Selic obs={len(s_meta)}")

    cenarios = []
    for exp_label, exp_val in [("0%", 0.0), ("25%", 0.25), ("50%", 0.50),
                              ("75%", 0.75), ("100%", 1.0)]:
        for pol_label, pol in [
            ("caixa=0", PoliticaCaixa("zero", tipo="zero")),
            ("caixa=meta100", PoliticaCaixa("meta100", tipo="selic", multiplicador=1.0)),
            ("caixa=meta90", PoliticaCaixa("meta90", tipo="selic", multiplicador=0.90)),
        ]:
            r = simular_alocacao(P, capital_inicial=1_000_000.0, exposicao=exp_val,
                politica_caixa=pol, taxa_caixa_aa=s_meta, dias_ano=252)
            cenarios.append({
                "exposicao": exp_label, "politica_caixa": pol_label,
                "retorno_acumulado": r["retorno_acumulado"],
                "exposicao_media": r["exposicao_media"],
                "tempo_fora_mercado": r["tempo_fora_mercado"],
            })

    # decisao: exemplo de vantagem/exposicao
    decisao = []
    for rets_lqd, cdi, risk in [(0.15, 0.13, 0.02), (0.10, 0.13, 0.01),
                               (0.05, 0.13, 0.02), (0.20, 0.13, 0.05)]:
        v = vantagem_esperada(rets_lqd, cdi, risk)
        decisao.append({"ret_esperado_liq": rets_lqd, "cdi": cdi, "penalidade_risco": risk,
                       "vantagem": v, "exposicao": exposicao_desde_vantagem(v, ecota=0.05)})

    print("\nCenarios (exposicao x politica de caixa):")
    for c in cenarios:
        print(f"  {c['exposicao']:>5} | {c['politica_caixa']:12s} | acc={c['retorno_acumulado']:+.4f} "
              f"exp_med={c['exposicao_media']:.2f} fora={c['tempo_fora_mercado']:.2f}")
    print("\nDecisao (vantagem/exposicao):")
    for d in decisao:
        print(f"  ret={d['ret_esperado_liq']:.2f} cdi={d['cdi']:.2f} risk={d['penalidade_risco']:.2f} "
              f"-> vant={d['vantagem']:+.4f} exp={d['exposicao']:.2f}")

    doc = os.path.join(args.out, "CASH_ALLOCATION_RESULTS.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# CASH_ALLOCATION_RESULTS.md — Alocacao e capital ocioso (ETAPA 3)\n\n")
        fh.write("Referencias: precos COTAHIST brutos (sem proventos/eventos corretidos — "
                 "ver DATA_INTEGRITY.md). Caixa: **Meta Selic (SGS 432) como referencia**, "
                 "NAO e rendimento recebido nem CDI (CDI/Selic diario 11/12 nao confiaveis; "
                 "ver SGS_AUDIT.md).\n\n")
        fh.write("| exposicao | politica caixa | retorno_accum | exp_media | tempo_fora |\n")
        fh.write("|---|---|---|---|---|\n")
        for c in cenarios:
            fh.write(f"| {c['exposicao']} | {c['politica_caixa']} | "
                     f"{c['retorno_acumulado']:+.4f} | {c['exposicao_media']:.2f} | "
                     f"{c['tempo_fora_mercado']:.2f} |\n")
        fh.write("\n## Decisao (vantagem = retorno_liq - cdi - penalidade_risco)\n\n")
        fh.write("| ret_liq | cdi | risco | vantagem | exposicao |\n|---|---|---|---|---|\n")
        for d in decisao:
            fh.write(f"| {d['ret_esperado_liq']:.2f} | {d['cdi']:.2f} | "
                     f"{d['penalidade_risco']:.2f} | {d['vantagem']:+.4f} | "
                     f"{d['exposicao']:.2f} |\n")
        fh.write("\nObservacao: exposicao 0% com caixa remunerado deve ser ~ taxa da referencia "
                 "(nao CDI); nao remuneracao em dobro (testado).\n")
    with open(os.path.join(args.out, "cash_allocation.json"), "w", encoding="utf-8") as fh:
        json.dump({"cenarios": cenarios, "decisao": decisao}, fh, ensure_ascii=False,
                  indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
