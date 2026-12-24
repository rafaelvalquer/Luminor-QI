"""CAMP-PTS Fase 1: triagem de 15 estrategias causais em 5 ativos.

Testa todas as estrategias do registro em 5 ativos (2021-2026) com execucao
causal (MotorExecucao), custos reais, caixa remunerado (CDI SGS 12).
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
from core.benchmark.execucao import backtest_causal
from core.macro.client import fetch_sgs
from core.strategies.strategies import ESTRATEGIAS


ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]


def _painel(ativos, ini, fim):
    series = {}
    for a in ativos:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        s = pd.Series({c.data: float(c.fechamento) for c in cs}, dtype=float).sort_index()
        if len(s) >= 150:
            series[a] = s
    return pd.DataFrame(series).sort_index() if series else pd.DataFrame()


def _rodar(P, estrategia, params, taxa_series):
    n = len(P)
    sinais = {}
    for col in P.columns:
        precos = P[col].values
        sig = np.zeros(n)
        for i in range(n):
            sig[i] = estrategia(precos, i, **params)
        sinais[col] = sig
    S = pd.DataFrame(sinais, index=P.index)
    res = backtest_causal(P, S, taxa_caixa_aa=taxa_series)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ativos", default="5", choices=["5", "20"])
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    args = ap.parse_args()

    ativos = ATIVOS_5 if args.ativos == "5" else ATIVOS_20
    P = _painel(ativos, args.ini, args.fim)
    print(f"Painel: {P.shape[0]} datas x {P.shape[1]} ativos")

    # CDI como serie diaria
    cdi = fetch_sgs(12, args.ini, args.fim)
    if cdi and len(cdi) > 0:
        cdi_df = pd.DataFrame(cdi, columns=["data", "valor"])
        cdi_df["data"] = pd.to_datetime(cdi_df["data"])
        # SGS 12 = percentual ao dia -> decimal diario
        cdi_df["taxa_diaria"] = cdi_df["valor"] / 100.0
        cdi_series = cdi_df.set_index("data")["taxa_diaria"]
        # capitalizacao direta pela taxa diaria
        taxa_series = cdi_series.reindex(P.index).ffill().bfill()
        # fallback: se ainda NaN, usar ultimo valor valido
        taxa_series = taxa_series.ffill().bfill()
    else:
        # sem dados reais: classificar como exploratorio
        print("AVISO: CDI indisponivel - resultados classificados como EXPLORATORIOS")
        taxa_series = pd.Series(0.0, index=P.index)
    print(f"CDI medio: {float(taxa_series.mean()):.4%}")

    resultados = []
    for nome, func in ESTRATEGIAS.items():
        try:
            # params default
            params = {}
            if nome == "sma_cross":
                params = {"fast": 20, "slow": 60}
            elif nome == "ema_cross":
                params = {"fast": 12, "slow": 26}
            elif nome == "rsi":
                params = {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0}
            elif nome == "momentum":
                params = {"window": 20}
            elif nome == "reversao_media":
                params = {"window": 20}
            elif nome == "breakout":
                params = {"window": 20}
            elif nome == "bollinger":
                params = {"window": 20}
            elif nome == "adx":
                params = {"window": 14}
            elif nome == "macd":
                params = {}
            elif nome == "combinada":
                params = {"modo": "sma+rsi"}
            elif nome == "donchian_breakout":
                params = {"window": 20}
            elif nome == "supertrend":
                params = {"window": 10, "mult": 3.0}
            elif nome == "turtle_trading":
                params = {"entry_w": 20, "exit_w": 10}
            elif nome == "median_cross":
                params = {"fast": 9, "slow": 21}
            elif nome == "pullback_ema21":
                params = {}

            res = _rodar(P, func, params, taxa_series)
            pat = res.patrimonio
            ret = float(pat.iloc[-1] / pat.iloc[0] - 1)
            rets = pat.pct_change().dropna()
            sharpe = float(rets.mean() / rets.std() * np.sqrt(252)) if rets.std() > 0 else 0.0
            maxdd = float((pat / pat.cummax() - 1).min())
            print(f"{nome:25s} ret={ret:.2%} sharpe={sharpe:.2f} maxdd={maxdd:.2%}")
            resultados.append({"estrategia": nome, "retorno": ret, "sharpe": sharpe, "maxdd": maxdd})
        except Exception as e:
            print(f"{nome:25s} ERRO: {e}")
            resultados.append({"estrategia": nome, "erro": str(e)})

    out = os.path.join(ROOT, "reports", "research", "PTS", f"pts_triagem_{args.ativos}ativos_{args.ini}_{args.fim}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
