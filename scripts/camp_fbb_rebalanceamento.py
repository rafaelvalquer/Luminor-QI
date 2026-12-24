"""V7.2 — Investigacao de custos e turnover por frequencia de rebalanceamento.

Compara rebalanceamento diario, semanal, quinzenal e mensal para estrategias
de momentum em 20 ativos, medindo:
- Turnover anualizado
- Custos acumulados
- Retorno liquido
- Sharpe liquido
- Max drawdown

Execucao causal (lag=1, backtest_causal), CDI (SGS 12 convertido), custos 0.2%.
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

REBAL_FREQS = {
    "diario": 1,
    "semanal": 5,
    "quinzenal": 10,
    "mensal": 21,
}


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


def _sinal_momentum(P, n=60):
    return (P.pct_change(n) > 0).astype(float)


def _aplicar_rebalanceamento(sinal, freq):
    """Rebalanceia sinal a cada `freq` dias (mantem posicao entre rebalanceamentos)."""
    if freq <= 1:
        return sinal
    out = sinal.copy()
    # manter sinal apenas nos dias de rebalanceamento, forward-fill entre eles
    mask = pd.Series(False, index=sinal.index)
    mask.iloc[::freq] = True
    out = out.where(mask, np.nan).ffill().fillna(0.0)
    return out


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

    sinal_base = _sinal_momentum(P, 60)

    linhas = []
    for nome_freq, freq in REBAL_FREQS.items():
        sinal = _aplicar_rebalanceamento(sinal_base, freq)
        r = backtest_causal(P, sinal, custo=args.custo, taxa_caixa_aa=taxa_cdi,
                            slippage=0.0, lag=1)
        eq = r.patrimonio
        rets = eq.pct_change().fillna(0.0)
        m, ab = _metricas(rets, mkt, eq)

        # turnover: rotacoes diarias medias
        trocas = sinal.diff().abs().sum(axis=1).fillna(0.0)
        turnover_anual = float(trocas.mean() * 252)

        linhas.append({
            "frequencia": nome_freq,
            "freq_dias": freq,
            "turnover_anual": turnover_anual,
            "custos_acum": float(r.custos.sum()),
            "acc": float(eq.iloc[-1] - 1),
            "sharpe": m.get("sharpe"),
            "mdd": m.get("max_drawdown"),
            "alfa_anual": ab.get("alfa_anualizado"),
            "beta": ab.get("beta"),
            "exposicao_media": float(r.exposicao.mean()),
            "reconciliado": r.reconciliado,
        })

        print(f"  {nome_freq:12s} (freq={freq:2d}d): turn/ano={turnover_anual:6.1f} "
              f"custos={r.custos.sum():6.1f} acc={eq.iloc[-1]-1:+.4f} "
              f"sharpe={m.get('sharpe'):.2f} alfa={ab.get('alfa_anualizado'):+.4f}")

    doc = os.path.join(args.out, "V72_REBALANCEAMENTO_CUSTOS.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# V7.2 — Custos e turnover por frequencia de rebalanceamento\n\n")
        fh.write("Estrategia: momentum_60 (long se pct_change(60)>0). Execucao causal "
                 "(lag=1, backtest_causal), CDI (SGS 12), custos 0.2%/lado, slippage 0. "
                 "Dados: preco bruto (sem proventos/eventos). Rebalanceamento: manter "
                 "sinal entre rebalanceamentos (forward-fill).\n\n")
        fh.write("| freq | dias | turnover/ano | custos_acum | acc | sharpe | mdd | alfa_anual | beta | expo_media | reconciliado |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|---|---|---|\n")
        for l in linhas:
            fh.write(f"| {l['frequencia']} | {l['freq_dias']} | {l['turnover_anual']:.1f} | "
                     f"{l['custos_acum']:.1f} | {l['acc']:+.4f} | {l['sharpe']:.2f} | "
                     f"{l['mdd']:+.4f} | {l['alfa_anual']:+.4f} | {l['beta']:.2f} | "
                     f"{l['exposicao_media']:.2f} | {l['reconciliado']} |\n")
    with open(os.path.join(args.out, "v72_rebalanceamento.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
