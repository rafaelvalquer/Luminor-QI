"""V7.2 — Backtest do fator interacao vol_20 x vol_60 (PROMISSORA na inferencia IC).

Constrói sinal: long nos ativos com (vol_20 * vol_60) no tercil superior,
cash nos demais. Execucao causal (lag=1, backtest_causal), custos+slippage,
caixa remunerado (Meta Selic proxy), reconciliacao. Testa em 3 periodos unicos
(2008-2009 crise, 2020 COVID, 2025-2026 recente) + global 2015-2026.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.benchmark.metrics import medir_tudo, alfa_beta
from core.benchmark.execucao import backtest_causal
from core.macro.client import fetch_sgs

ATIVOS = ["ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3", "SAPR4",
          "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3", "KLBN4", "MDIA3",
          "ABEV3", "PSSA3", "BBSE3", "FLRY3"]

PERIODOS = {
    "2008_2009": ("2008-01-01", "2009-12-31"),
    "2020": ("2020-01-01", "2020-12-31"),
    "2025_2026": ("2025-01-01", "2026-12-31"),
    "2015_2026_global": ("2015-01-01", "2026-12-31"),
}


def _painel_full(ativos, ini, fim):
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


def _fator_interacao_vol(P):
    vol20 = P.pct_change().rolling(20).std()
    vol60 = P.pct_change().rolling(60).std()
    inter = vol20 * vol60
    mediana = inter.expanding(min_periods=100).median()
    sinal = (inter >= mediana).astype(float)
    return sinal.fillna(0.0)


def _taxa_caixa(ini, fim, P):
    try:
        meta = fetch_sgs(432, ini, fim)
        s_meta = pd.Series({d: float(v) for d, v in meta}).sort_index()
        s_meta.index = pd.to_datetime(s_meta.index)
        if len(s_meta) and s_meta.abs().max() > 1.0:
            s_meta = s_meta / 100.0
        return s_meta.reindex(P.index).ffill().fillna(0.0)
    except Exception:
        return pd.Series(0.0, index=P.index)


def _metricas(rets, benchmark, equity):
    n = min(len(rets), len(benchmark))
    m = medir_tudo(rets.values[:n], benchmark=benchmark.values[:n],
                   mercados=benchmark.values[:n], rf=0.0, equity=equity.values[:n])
    ab = alfa_beta(rets.values[:n], benchmark.values[:n], rf=0.0)
    return m, ab


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v72")
    ap.add_argument("--custo", type=float, default=0.002)
    ap.add_argument("--slippage", type=float, default=0.0)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    # carrega uma vez (maior periodo) e fatia
    P_full = _painel_full(ATIVOS, 2008, 2026)
    if P_full.empty or len(P_full.columns) < 5:
        print("sem dados suficientes")
        return 1
    P_full.index = pd.to_datetime(P_full.index)
    print(f"painel full: {P_full.shape[0]} datas x {P_full.shape[1]} ativos")

    taxa_full = _taxa_caixa(2008, 2026, P_full)

    linhas = []
    for nome_periodo, (ini_s, fim_s) in PERIODOS.items():
        ini = pd.Timestamp(ini_s)
        fim = pd.Timestamp(fim_s)
        mask = (P_full.index >= ini) & (P_full.index <= fim)
        P = P_full.loc[mask]
        if P.empty or len(P.columns) < 5:
            print(f"{nome_periodo}: sem dados")
            continue
        print(f"{nome_periodo}: {P.shape[0]} datas x {P.shape[1]} ativos")

        taxa_caixa = taxa_full.loc[mask]

        rets_mkt = P.pct_change(fill_method=None).fillna(0.0)
        mkt = rets_mkt.mean(axis=1)

        sinal = _fator_interacao_vol(P)
        expo_media = float(sinal.values.mean())

        bh = (rets_mkt * (1.0 / P.shape[1])).sum(axis=1)
        eq_bh = (1.0 + bh).cumprod()

        r = backtest_causal(P, sinal, custo=args.custo, taxa_caixa_aa=taxa_caixa,
                            slippage=args.slippage, lag=1)
        eq_strat = r.patrimonio
        rets_strat = eq_strat.pct_change().fillna(0.0)

        m, ab = _metricas(rets_strat, mkt, eq_strat)
        m_bh, ab_bh = _metricas(bh, mkt, eq_bh)

        linhas.append({
            "periodo": nome_periodo,
            "n_ativos": int(P.shape[1]),
            "n_datas": int(P.shape[0]),
            "exposicao_media": expo_media,
            "estrategia_acc": float(eq_strat.iloc[-1] - 1),
            "estrategia_sharpe": m.get("sharpe"),
            "estrategia_mdd": m.get("max_drawdown"),
            "estrategia_alfa_anual": ab.get("alfa_anualizado"),
            "estrategia_beta": ab.get("beta"),
            "estrategia_custos": float(r.custos.sum()),
            "estrategia_reconciliado": r.reconciliado,
            "bh_acc": float(eq_bh.iloc[-1] - 1),
            "bh_sharpe": m_bh.get("sharpe"),
            "bh_mdd": m_bh.get("max_drawdown"),
        })

        print(f"  Estrategia: acc={eq_strat.iloc[-1]-1:+.3f} sharpe={m.get('sharpe'):.2f} "
              f"alfa={ab.get('alfa_anualizado'):+.4f} beta={ab.get('beta'):.2f} "
              f"custos={r.custos.sum():.1f} rec={r.reconciliado}")
        print(f"  B&H:       acc={eq_bh.iloc[-1]-1:+.3f} sharpe={m_bh.get('sharpe'):.2f}")

    doc = os.path.join(args.out, "V72_INTERACAO_VOL_BACKTEST.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# V7.2 — Backtest fator interacao vol_20 x vol_60\n\n")
        fh.write("Sinal: long quando (vol_20 * vol_60) >= mediana expanding (ambos altos), cash senao. "
                 "Execucao causal (lag=1, backtest_causal), custos+slippage, caixa Meta Selic proxy. "
                 "Dados: preco bruto (sem proventos/eventos).\n\n")
        fh.write("| periodo | n_ativos | expo_media | est_acc | est_sharpe | est_alfa | est_beta | est_mdd | est_custos | bh_acc | bh_sharpe | reconciliado |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for l in linhas:
            fh.write(f"| {l['periodo']} | {l['n_ativos']} | {l['exposicao_media']:.2f} | "
                     f"{l['estrategia_acc']:+.4f} | {l['estrategia_sharpe']:.2f} | "
                     f"{l['estrategia_alfa_anual']:+.4f} | {l['estrategia_beta']:.2f} | "
                     f"{l['estrategia_mdd']:+.4f} | {l['estrategia_custos']:.1f} | "
                     f"{l['bh_acc']:+.4f} | {l['bh_sharpe']:.2f} | {l['estrategia_reconciliado']} |\n")
    with open(os.path.join(args.out, "v72_interacao_vol.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
