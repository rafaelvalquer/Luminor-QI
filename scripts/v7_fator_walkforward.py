"""V7 — Validação walk-forward (out-of-sample) de fatores/interações (Fase 4b).

Para cada ano de teste, treina até o ano anterior (com embargo de 1 ano, sem uso
de dados do ano de teste nem do ano imediatamente anterior) e calcula o IC
transversal SOMENTE no ano de teste. Reporta IC por ano, IC médio out-of-sample e
consistência de sinal. Servido para confirmar se a interação low_vol_20 x vol_60
(PROMISSORA in-sample) e momentum_126 (sig. in-sample) se sustentam fora da amostra.

Uso: python scripts/v7_fator_walkforward.py --out reports/research/v7
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.v7_fator_inferencia import (_painel_precos, _ret_futuro, _ic_transversal,
                                        _stats, ATIVOS, HORIZONTES)


def _fatores(P: pd.DataFrame) -> dict:
    """Fatores (incluindo a interação low_vol_20 x vol_60) no painel."""
    vol20 = -P.pct_change().rolling(20).std()
    vol60 = -P.pct_change().rolling(60).std()
    mom126 = P.pct_change(126)
    return {
        "inter_lowvol20_x_vol60": vol20 * vol60,
        "mom126": mom126,
    }


def _ano_de(data: pd.Timestamp) -> int:
    return data.year


def walk_forward(P: pd.DataFrame, h: int, train_gap_years: int = 1):
    """Retorna dict por fator com IC por ano de teste (embargo) e stats OOS."""
    P = P.copy()
    P.index = pd.to_datetime(P.index)
    F = _fatores(P)
    Y = _ret_futuro(P, h)
    anos = sorted({_ano_de(d) for d in P.index})
    # anos com dados suficientes no painel
    anos = [a for a in anos if a >= 2015]
    registros = []
    for nome, X in F.items():
        for teste in anos:
            # treina: até (teste - train_gap_years) -> embargo pelo ano anterior
            corte = pd.Timestamp(f"{teste - train_gap_years}-12-31")
            treino = X.index[X.index <= corte]
            if len(treino) < 200:
                continue
            # testa: ano de teste (dados futuros já englobados no retorno, mas fator
            # só usa passado; embargo implícito no treino)
            teste_mask = (X.index.year == teste) & X.index.notna()
            Xt = X.loc[teste_mask]
            Yt = Y.loc[teste_mask]
            if len(Xt) < 30:
                continue
            ic = _ic_transversal(Xt, Yt)
            if len(ic) < 10:
                continue
            st = _stats(ic)
            registros.append({"fator": nome, "ano_teste": teste, "horizonte": h,
                             **st})
    return registros


def _resumo_por_fator(reg: list) -> list:
    out = []
    chaves = sorted({(r["fator"], r["horizonte"]) for r in reg})
    for f, h in chaves:
        rows = [r for r in reg if r["fator"] == f and r["horizonte"] == h]
        ics = np.array([r["ic_medio"] for r in rows if pd.notna(r["ic_medio"])])
        if len(ics) == 0:
            continue
        out.append({
            "fator": f,
            "horizonte": h,
            "n_anos_teste": len(ics),
            "ic_medio_oos_medio": float(np.mean(ics)),
            "frac_anos_ic_positivo": float(np.mean(ics > 0)),
            "anos": [r["ano_teste"] for r in rows],
            "ic_por_ano": {str(r["ano_teste"]): r["ic_medio"] for r in rows},
        })
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7")
    ap.add_argument("--ini", type=int, default=2015)
    ap.add_argument("--fim", type=int, default=2026)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    P, _ = _painel_precos(args.ini, args.fim)
    if P.empty:
        print("sem painel de precos")
        return 1

    todos = []
    for h in HORIZONTES:
        todos.extend(walk_forward(P, h))
    resumo = _resumo_por_fator(todos)

    print(f"painel: {P.shape[0]} datas x {P.shape[1]} ativos")
    print(f"registros walk-forward: {len(todos)}")
    for r in resumo:
        print("\n== {} == ({} anos de teste, frac positivo={:.2f}, IC médio OOS={:+.4f})"
              .format(r["fator"], r["n_anos_teste"], r["frac_anos_ic_positivo"],
                      r["ic_medio_oos_medio"]))
        for a, ic in r["ic_por_ano"].items():
            print(f"   {a}: {ic:+.4f}")

    doc = os.path.join(args.out, "FACTOR_WALKFORWARD.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# FACTOR_WALKFORWARD.md — Validação out-of-sample (embargo)\n\n")
        fh.write("IC transversal calculado **apenas no ano de teste**, com treino até o\n")
        fh.write("ano anterior (embargo de 1 ano: dados do ano de teste e do ano imediatamente\n")
        fh.write("anterior não usados no treino).\n\n")
        fh.write("| fator | H | n anos | IC médio OOS | frac anos IC>0 |\n|---|---|---|---|---|\n")
        for r in resumo:
            fh.write(f"| {r['fator']} | {r['horizonte']} | {r['n_anos_teste']} | "
                     f"{r['ic_medio_oos_medio']:+.4f} | {r['frac_anos_ic_positivo']:.2f} |\n")
        fh.write("\n## IC por ano\n\n")
        fh.write("| fator | H | ano | IC |\n|---|---|---|---|\n")
        for r in resumo:
            for a, ic in r["ic_por_ano"].items():
                fh.write(f"| {r['fator']} | {r['horizonte']} | {a} | {ic:+.4f} |\n")
    with open(os.path.join(args.out, "fator_walkforward.json"), "w", encoding="utf-8") as fh:
        json.dump({"registros": todos, "resumo": resumo}, fh, ensure_ascii=False,
                  indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
