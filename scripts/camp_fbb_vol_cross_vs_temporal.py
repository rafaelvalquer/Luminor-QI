"""V7.2 — Volatilidade combinada: selecao transversal vs sinal temporal.

Compara duas abordagens para o fator interacao vol_20 x vol_60:
A) Sinal temporal: long em todos os ativos quando vol_20*vol_60 >= mediana expanding
B) Selecao transversal: long nos top-K ativos por vol_20*vol_60 em cada data

Execucao causal (lag=1, backtest_causal), CDI (SGS 12), custos 0.2%.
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


def _taxa_cdi(ini, fim, P):
    try:
        cdi = fetch_sgs(12, ini, fim)
        s_cdi = pd.Series({d: float((1.0 + v/100.0)**252 - 1.0) for d, v in cdi}).sort_index()
        s_cdi.index = pd.to_datetime(s_cdi.index)
        return s_cdi.reindex(P.index).ffill().fillna(0.0)
    except Exception:
        return pd.Series(0.0, index=P.index)


def _interacao_vol(P):
    vol20 = P.pct_change().rolling(20).std()
    vol60 = P.pct_change().rolling(60).std()
    return vol20 * vol60


def _sinal_temporal(P):
    """Long em todos quando interacao >= mediana expanding."""
    inter = _interacao_vol(P)
    mediana = inter.expanding(min_periods=100).median()
    return (inter >= mediana).astype(float).fillna(0.0)


def _sinal_cross_sectional(P, top_k=5):
    """Long nos top-K ativos por interacao em cada data."""
    inter = _interacao_vol(P)
    sinal = pd.DataFrame(0.0, index=P.index, columns=P.columns)
    for d in P.index:
        row = inter.loc[d]
        valid = row.dropna()
        if len(valid) < top_k:
            continue
        top_assets = valid.nlargest(top_k).index
        sinal.loc[d, top_assets] = 1.0
    return sinal.fillna(0.0)


def _metricas(rets, benchmark, equity):
    n = min(len(rets), len(benchmark))
    m = medir_tudo(rets.values[:n], benchmark=benchmark.values[:n],
                   mercados=benchmark.values[:n], rf=0.0, equity=equity.values[:n])
    ab = alfa_beta(rets.values[:n], benchmark.values[:n], rf=0.0)
    return m, ab


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v72")
    ap.add_argument("--ini", type=int, default=2018)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--custo", type=float, default=0.002)
    ap.add_argument("--top-k", type=int, default=5)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    P = _painel(ATIVOS, args.ini, args.fim)
    if P.empty or len(P.columns) < 5:
        print("sem dados")
        return 1
    P.index = pd.to_datetime(P.index)
    print(f"painel: {P.shape[0]} datas x {P.shape[1]} ativos")

    taxa_cdi = _taxa_cdi(args.ini, args.fim, P)
    rets_mkt = P.pct_change(fill_method=None).fillna(0.0)
    mkt = rets_mkt.mean(axis=1)

    # buy & hold
    bh = (rets_mkt * (1.0 / P.shape[1])).sum(axis=1)
    eq_bh = (1.0 + bh).cumprod()
    m_bh, ab_bh = _metricas(bh, mkt, eq_bh)

    abordagens = {
        "temporal_mediana": _sinal_temporal(P),
        f"cross_sectional_top{args.top_k}": _sinal_cross_sectional(P, args.top_k),
    }

    linhas = []
    for nome, sinal in abordagens.items():
        expo_media = float(sinal.values.mean())
        r = backtest_causal(P, sinal, custo=args.custo, taxa_caixa_aa=taxa_cdi,
                            slippage=0.0, lag=1)
        eq = r.patrimonio
        rets = eq.pct_change().fillna(0.0)
        m, ab = _metricas(rets, mkt, eq)

        linhas.append({
            "abordagem": nome,
            "expo_media": expo_media,
            "acc": float(eq.iloc[-1] - 1),
            "sharpe": m.get("sharpe"),
            "mdd": m.get("max_drawdown"),
            "alfa_anual": ab.get("alfa_anualizado"),
            "beta": ab.get("beta"),
            "custos_acum": float(r.custos.sum()),
            "reconciliado": r.reconciliado,
        })

        print(f"  {nome:30s}: expo={expo_media:.2f} acc={eq.iloc[-1]-1:+.4f} "
              f"sharpe={m.get('sharpe'):.2f} alfa={ab.get('alfa_anualizado'):+.4f} "
              f"custos={r.custos.sum():.1f} rec={r.reconciliado}")

    print(f"  {'buy_and_hold':30s}: acc={eq_bh.iloc[-1]-1:+.4f} sharpe={m_bh.get('sharpe'):.2f}")

    doc = os.path.join(args.out, "V72_VOL_CROSS_VS_TEMPORAL.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# V7.2 — Volatilidade combinada: selecao transversal vs sinal temporal\n\n")
        fh.write("Fator: interacao vol_20 x vol_60. Abordagem A (temporal): long em todos "
                 "quando vol_20*vol_60 >= mediana expanding. Abordagem B (cross-sectional): "
                 "long nos top-K ativos por vol_20*vol_60 em cada data. "
                 "Execucao causal (lag=1, backtest_causal), CDI (SGS 12), custos 0.2%. "
                 "Dados: preco bruto (sem proventos/eventos).\n\n")
        fh.write("| abordagem | expo_media | acc | sharpe | mdd | alfa_anual | beta | custos | reconciliado |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|---|\n")
        for l in linhas:
            fh.write(f"| {l['abordagem']} | {l['expo_media']:.2f} | {l['acc']:+.4f} | "
                     f"{l['sharpe']:.2f} | {l['mdd']:+.4f} | {l['alfa_anual']:+.4f} | "
                     f"{l['beta']:.2f} | {l['custos_acum']:.1f} | {l['reconciliado']} |\n")
        fh.write(f"| buy_and_hold | 1.00 | {eq_bh.iloc[-1]-1:+.4f} | {m_bh.get('sharpe'):.2f} | "
                 f"{m_bh.get('max_drawdown'):+.4f} | {ab_bh.get('alfa_anualizado'):+.4f} | "
                 f"{ab_bh.get('beta'):.2f} | 0.0 | True |\n")
    with open(os.path.join(args.out, "v72_vol_cross_vs_temporal.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
