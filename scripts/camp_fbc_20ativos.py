"""CAMP-FBC — Generalizacao para 20 ativos e por regime (ETAPA 36).

Painel dos 20 ativos; estrategias (momentum 60, SMA 20/60) com contabilidade nova
(custos, caixa na Meta Selic como referencia); regimes definidos POINT-IN-TIME a
partir de dados passados (volatilidade trailing 60 e nivel de Meta Selic trailing),
sem uso de informacao futura. Reporta desempenho por regime e global, e alpha vs
carteira iguais. Dados: preco bruto (sem proventos/eventos) — limitacao.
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
from core.benchmark.metrics import alfa_beta, medir_tudo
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
        if len(s) >= 150:
            serias[a] = s
    return pd.DataFrame(serias).sort_index() if serias else pd.DataFrame()


def _regimes_pit(P, meta_selic_aa: pd.Series | None, vol_n=60, q=0.33):
    """Regimes point-in-time: alta/baixa vol (tercis trailing) e Selic alta/baixa.

    Usa apenas informacao ate cada data (rolling/ffill). Retorna DataFrame com
    colunas vol_regime (alto/baixo) e selic_regime (alto/baixo).
    """
    vol = P.pct_change().rolling(vol_n).std().mean(axis=1)
    # tercis calculados de forma expanding/expanding para nao usar futuro:
    # usa mediana expanding até a data (PIT)
    vol_cut = vol.expanding(min_periods=250).median()
    vol_regime = np.where(vol > vol_cut, "vol_alta", "vol_baixa")
    if meta_selic_aa is not None and len(meta_selic_aa) > 0:
        selic = meta_selic_aa.reindex(P.index).ffill().fillna(0.0)
        selic_cut = selic.expanding(min_periods=250).median()
        selic_regime = np.where(selic > selic_cut, "selic_alta", "selic_baixa")
    else:
        selic_regime = np.array(["desconhecido"] * len(P), dtype=object)
    return pd.DataFrame({"vol_regime": vol_regime, "selic_regime": selic_regime},
                       index=P.index)


def _ret_estrategias_causal(P):
    """Retornos causais (lag=1: sinal T -> execucao T+1), iguais pesos, sem custos.

    Usado para analise por regime (PIT). Sem custos/caixa aqui para isolar o sinal;
    a curva global corrigida (com custos/caixa/reconciliacao) e calculada em main.
    """
    rets = P.pct_change(fill_method=None).fillna(0.0)
    out = {}
    # sinais no fechamento, deslocados 1 dia (execucao T+1) -> sem look-ahead
    mom = P.pct_change(60)
    sig_mom = (mom > 0).astype(float).shift(1).fillna(0.0)
    out["momentum_60"] = (sig_mom * rets).mean(axis=1)
    sig2 = (P.rolling(20).mean() > P.rolling(60).mean()).astype(float).shift(1).fillna(0.0)
    out["sma_20_60"] = (sig2 * rets).mean(axis=1)
    return pd.DataFrame(out).fillna(0.0)


def _ret_estrategias(P):
    # mantido para compat: versao antiga (NAO usar para conclusao; tem look-ahead)
    rets = P.pct_change(fill_method=None).fillna(0.0)
    out = {}
    mom = P.pct_change(60)
    out["momentum_60"] = ((mom > 0).astype(float) * rets).mean(axis=1)
    sig2 = (P.rolling(20).mean() > P.rolling(60).mean()).astype(float)
    out["sma_20_60"] = (sig2 * rets).mean(axis=1)
    return pd.DataFrame(out).fillna(0.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7/financial")
    ap.add_argument("--ini", type=int, default=2018)
    ap.add_argument("--fim", type=int, default=2026)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    P = _painel(ATIVOS, args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    print(f"painel {P.shape[0]} datas x {P.shape[1]} ativos: {list(P.columns)}")
    P.index = pd.to_datetime(P.index)

    # CDI (serie SGS 12, % ao dia) -> taxa anualizada decimal
    try:
        cdi = fetch_sgs(12, args.ini, args.fim)
        # SGS 12 = CDI diario em % ao dia. Converter para taxa anualizada decimal.
        s_cdi = pd.Series({d: float((1.0 + v/100.0)**252 - 1.0) for d, v in cdi}).sort_index()
        s_cdi.index = pd.to_datetime(s_cdi.index)
        s_meta = s_cdi  # compat: variavel usada abaixo
    except Exception:
        s_meta = pd.Series(dtype=float)

    reg = _regimes_pit(P, s_meta if len(s_meta) else None)
    R = _ret_estrategias_causal(P)  # causal (lag 1), sem custos/caixa para analise por regime
    rets = P.pct_change(fill_method=None).fillna(0.0)
    mkt = rets.mean(axis=1)

    # curva global CORRIGIDA (integral): momentum_60 causal com custos, caixa (proxy)
    # e reconciliacao via backtest_causal
    sig_mom_full = (P.pct_change(60) > 0).astype(float)
    from core.benchmark.execucao import backtest_causal
    rb = backtest_causal(P, sig_mom_full, custo=0.002, taxa_caixa_aa=(s_meta.reindex(P.index).ffill().fillna(0.0) if len(s_meta) else None), lag=1)
    eq_corr = rb.patrimonio

    linhas = []
    for nome in R.columns:
        r = R[nome]
        for regcol in ["vol_regime", "selic_regime"]:
            for val in sorted(reg[regcol].dropna().unique()):
                mask = (reg[regcol] == val).values
                if mask.sum() < 60:
                    continue
                rr = r.values[mask]
                mm = mkt.values[mask]
                if len(rr) < 30:
                    continue
                ab = alfa_beta(rr, mm, rf=0.0)
                linhas.append({"estrategia": nome, "regime_crit": regcol, "regime": val,
                              "n": int(mask.sum()), "acc": float(np.prod(1+rr)-1),
                              "alfa_anual": ab.get("alfa_anualizado"), "beta": ab.get("beta"),
                              "metodologia": "causal_lag1_sem_custos"})
        ab = alfa_beta(r.values, mkt.values, rf=0.0)
        linhas.append({"estrategia": nome, "regime_crit": "global", "regime": "todos",
                      "n": int(len(R)), "acc": float(np.prod(1+r.values)-1),
                      "alfa_anual": ab.get("alfa_anualizado"), "beta": ab.get("beta"),
                      "metodologia": "causal_lag1_sem_custos"})
    # linha integral corrigida (momentum_60)
    ab_c = alfa_beta(eq_corr.pct_change().fillna(0.0).values, mkt.values, rf=0.0)
    linhas.append({"estrategia": "momentum_60", "regime_crit": "global_integral",
                   "regime": "todos", "n": int(len(eq_corr)),
                   "acc": float(eq_corr.iloc[-1] - 1),
                   "alfa_anual": ab_c.get("alfa_anualizado"), "beta": ab_c.get("beta"),
                   "metodologia": "integral_causal_custos_caixa_reconciliado",
                   "reconciliado": rb.reconciliado, "custos_acum": float(rb.custos.sum())})

    print("\nResumo por regime (acc e alfa anual vs iguais):")
    df = pd.DataFrame(linhas)
    # printa globais e contagens por regime
    glob = df[df.regime_crit == "global"]
    for _, x in glob.iterrows():
        print(f"  GLOBAL {x['estrategia']:14s} acc={x['acc']:+.3f} alfa={x['alfa_anual']:+.4f} beta={x['beta']:.2f}")
    print("\nPor regime (amostras):")
    piv = df[df.regime_crit != "global"].pivot_table(
        index=["estrategia", "regime_crit", "regime"], values="n", aggfunc="first")
    print(piv.to_string())

    doc = os.path.join(args.out, "CAMP_FBC_20_ATIVOS.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# CAMP_FBC_20_ATIVOS.md — Generalização/regimes (ETAPA 36)\n\n")
        fh.write(f"Painel: {P.shape[1]} ativos, {P.shape[0]} datas ({args.ini}-{args.fim}). "
                 "Preco bruto (sem proventos/eventos). Regimes PIT (vol trailing 60 / "
                 "Meta Selic trailing medianas). V7.2: estrategias causais (lag=1, execucao "
                 "T+1, sem look-ahead); curva global integral com custos/caixa/reconciliacao. "
                 "Resultados antigos (ex. +927%) sao INVALIDOS para homeologacao (preservados).\n\n")
        fh.write("| estrategia | regime_crit | regime | n | acc | alfa_anual | beta | metodologia |\n")
        fh.write("|---|---|---|---|---|---|---|---|\n")
        for _, x in df.sort_values(["regime_crit", "estrategia", "regime"]).iterrows():
            fh.write(f"| {x['estrategia']} | {x['regime_crit']} | {x['regime']} | "
                     f"{int(x['n'])} | {x['acc']:+.4f} | "
                     f"{x['alfa_anual'] if x['alfa_anual'] is not None and np.isfinite(x['alfa_anual']) else float('nan'):+.4f} | "
                     f"{x['beta'] if x['beta'] is not None and np.isfinite(x['beta']) else float('nan'):.2f} | "
                     f"{x.get('metodologia','')} |\n")
        fh.write("\nLeitura: regimes PIT (sem futuro). Indicar estrategias com alfa positivo "
                 "de forma consistente por regime; nao homologar por um unico regime.\n")
    with open(os.path.join(args.out, "camp_fbc_20ativos.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
