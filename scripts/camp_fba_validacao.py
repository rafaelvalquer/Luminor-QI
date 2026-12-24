"""CAMP-FBA (validacao) — CSCV/PBO/DSR e stationary bootstrap (ETAPA 18).

Constrói uma matriz de retornos de estrategias (bateria sobre 5 ativos, 2021-2026)
e avalia:
  - DSR (deflated) ajustando por nº de estrategias testadas;
  - CSCV/PBO (probabilidade de overfit);
  - IC do Sharpe por stationary bootstrap.
Reporta se a estrategia sobrevive a penalizacao por multi-testing/overfitting.
Dados: preco bruto (sem proventos/eventos) — limitacao registrada.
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
from core.research.validacao_avancada import (cscv, deflated_sharpe_ratio,
    stationary_bootstrap_sharpe_ci, holm_bonferroni)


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
        if len(s) >= 150:
            serias[a] = s
    return pd.DataFrame(serias).sort_index() if serias else pd.DataFrame()


def _ret_estrategias(P):
    rets = P.pct_change(fill_method=None).fillna(0.0)
    out = {}
    # momentum 60 (long se mom>0), 10% cash — sinal deslocado 1 (causal, execucao T+1)
    mom = P.pct_change(60)
    sig = (mom > 0).astype(float).shift(1).fillna(0.0)
    out["momentum_60"] = (sig * rets).mean(axis=1)
    # SMA 20/60
    sig2 = (P.rolling(20).mean() > P.rolling(60).mean()).astype(float).shift(1).fillna(0.0)
    out["sma_20_60"] = (sig2 * rets).mean(axis=1)
    # reversao 20
    sig3 = (P.pct_change(20) < 0).astype(float).shift(1).fillna(0.0)
    out["reversao_20"] = (sig3 * rets).mean(axis=1)
    # mom/risco
    vol = P.pct_change().rolling(20).std()
    ar = mom / vol
    sig4 = ((ar > 0.02) & (vol > 0)).astype(float).shift(1).fillna(0.0)
    out["mom_risco_60"] = (sig4 * rets).mean(axis=1)
    return pd.DataFrame(out).fillna(0.0)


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
    R = _ret_estrategias(P)
    print(f"matriz {R.shape[0]}x{R.shape[1]}: {list(R.columns)}")

    # DSR para a estrategia com melhor Sharpe bruto, ajustando por N testadas
    sharpe = R.mean() / R.std(ddof=1) * np.sqrt(252)
    best = sharpe.idxmax()
    dsr = deflated_sharpe_ratio(R[best].values, n_strategias_testeadas=len(R.columns))
    # CSCV/PBO
    cv = cscv(R.values, n_splits=10)
    # stationary bootstrap CI para a melhor
    sb = stationary_bootstrap_sharpe_ci(R[best].values, expected_block=10, n_bootstrap=400)
    # holm sobre os Sharpe (como p-valores proxy nao valido) -> apenas informativo:
    print(f"\nSharpe por estrategia: { {k: round(float(v),2) for k,v in sharpe.items()} }")
    print(f"melhor: {best}")
    print(f"DSR (N={len(R.columns)} testadas): sharpe_anual={dsr.get('sharpe_anualizado'):.2f} "
          f"esperanca_max={dsr.get('sr_esperanca_max'):.2f} DSR_prob={dsr.get('dsr_probabilidade'):.4f}")
    print(f"CSCV: combinacoes={cv.get('n_combinacoes')} PBO={cv.get('pbo'):.3f}")
    print(f"Stationary bootstrap Sharpe {best}: IC95=[{sb.get('ic_inferior'):.2f}, "
          f"{sb.get('ic_superior'):.2f}]")

    sobrevive = (dsr.get("dsr_probabilidade") is not None
                 and dsr["dsr_probabilidade"] > 0.95 and cv.get("pbo", 1) < 0.5)
    print(f"\nSobrevive (DSR_prob>0.95 e PBO<0.5)? {sobrevive}")

    doc = os.path.join(args.out, "VALIDATION_CSCV_DSR.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# VALIDATION_CSCV_DSR.md — Validacao robusta (ETAPA 18)\n\n")
        fh.write("Dados: preco bruto (sem proventos/eventos) — limitacao registrada.\n\n")
        fh.write(f"- Estrategias (N={len(R.columns)}): {list(R.columns)}\n")
        fh.write(f"- Melhor por Sharpe: {best} (Sharpe {sharpe.max():.2f})\n")
        fh.write(f"- DSR: sharpe_anual={dsr.get('sharpe_anualizado'):.2f}, "
                 f"esperanca_max(N testadas)={dsr.get('sr_esperanca_max'):.2f}, "
                 f"DSR_prob={dsr.get('dsr_probabilidade'):.4f} (skew={dsr.get('assimetria'):.2f}, "
                 f"kurt={dsr.get('curtura'):.2f})\n")
        fh.write(f"- CSCV: combinacoes={cv.get('n_combinacoes')}, PBO={cv.get('pbo'):.3f}, "
                 f"logit_medio={cv.get('logit_medio'):.3f}\n")
        fh.write(f"- Stationary bootstrap Sharpe IC95: [{sb.get('ic_inferior'):.2f}, "
                 f"{sb.get('ic_superior'):.2f}]\n")
        fh.write(f"- Sobrevive (DSR>0 e PBO<0.5)? {sobrevive}\n")
        fh.write("\nLeitura: DSR penaliza por nº de tentativas; PBO/CSCV estima overfit; "
                 "IC bootstrap incide incerteza do Sharpe. Todos com dados de preco bruto.\n")
    with open(os.path.join(args.out, "validation_cscv_dsr.json"), "w", encoding="utf-8") as fh:
        json.dump({"melhor": best, "sharpe": {k: float(v) for k, v in sharpe.items()},
                   "dsr": {k: (float(v) if isinstance(v, (int, float, np.floating)) else v)
                           for k, v in dsr.items()},
                   "cscv": cv, "stationary_bootstrap": sb, "sobrevive": bool(sobrevive)},
                  fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
