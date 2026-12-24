"""CAMP-FBB — Reavaliacao historica com metodologia nova vs antiga (ETAPA 22/35).

Para 5 ativos representativos, executa uma bateria de estrategias transparente
(SMA cross, momentum 60, reversao 20, momentum-ajustado-risco) com:
  NOVA: custos por troca, caixa remunerado (Meta Selic 432 como referencia),
        exposicao 0/100 pelo sinal, metricas (medir_tudo), alfa/beta vs carteira
        iguais, exposicao/tempo-fora.
  ANTIGA: analoga sem custos, sem remuneracao de caixa, benchmark = preco
        (retorno bruto) — metodologia antiga.
Preserva resultados originais (nao sobrescreve); publica diferencas e causas.
Dados: preco bruto (sem proventos/eventos corretidos) — limitacao registrada.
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
from core.benchmark.metrics import medir_tudo, alfa_beta
from core.benchmark.cash_allocation import PoliticaCaixa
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
        if len(s) >= 150:
            serias[a] = s
    return pd.DataFrame(serias).sort_index() if serias else pd.DataFrame()


def _sinal_sma(P, curto=20, longo=60):
    fast = P.rolling(curto).mean()
    slow = P.rolling(longo).mean()
    return (fast > slow).astype(float)  # por ativo/data


def _sinal_momentum(P, n=60):
    return (P.pct_change(n) > 0).astype(float)


def _sinal_reversao(P, n=20):
    # reversion: long se retorno n dias < 0 (exagerado), senao cash
    return (P.pct_change(n) < 0).astype(float)


def _sinal_mom_risco(P, n=60, vol_n=20, limiar=0.02):
    mom = P.pct_change(n)
    vol = P.pct_change().rolling(vol_n).std()
    ar = mom / vol  # momentum por unidade de risco
    # nao identico a mom>0: exige ar acima de um limiar (evita redundancia e
    # filtra momentos fracos/ruidosos)
    return ((ar > limiar) & (vol > 0)).astype(float)


def _backtest(P, sinal, custo, taxa_caixa_aa, politica_mult=1.0, dias_ano=252,
             use_nova=True):
    """Backtest de carteira igualada entre ativos com sinal por ativo.

    Sinal: DataFrame 0/1 por ativo/data (expostos ou cash). Retorno diario =
    media(sinal*rets) - custo*troca. Caixa remunerado pela fracao fora do mercado
    (simples: aplicamos taxa_caixa ao retorno nao gerado via exposicao media).
    Retorna (ret_diario, exposicao_media, acoes_troca).
    """
    rets = P.pct_change(fill_method=None).fillna(0.0)
    sinal = sinal.reindex_like(P).fillna(0.0)
    pesos_ativos = 1.0 / P.shape[1]
    pos = sinal * pesos_ativos  # peso efetivo por ativo (soma = exposicao media diaria)
    ret = (pos * rets).sum(axis=1)
    if use_nova and custo > 0:
        troca = pos.diff().abs().sum(axis=1).fillna(0.0)
        ret = ret - custo * troca
    ret = ret.fillna(0.0)
    expo = pos.sum(axis=1)  # exposicao total diaria (0..1)
    # caixa remunerado: aplicamos ao nao-exposto como um "retorno complementar"
    # via multiplicacao da equity: implementamos ajuste na equity no loop externo.
    return ret, expo, (troca if (use_nova and custo > 0) else pd.Series(0.0, index=P.index))


def _equity_com_caixa(ret, expo, taxa_caixa_aa, usar_caixa, dias_ano=252):
    """Equity aplicando caixa remunerado na fracao (1-expo) quando usar_caixa."""
    cap = 1.0
    out = []
    for i in range(len(ret)):
        r = float(ret.iloc[i]) if hasattr(ret, "iloc") else float(ret[i])
        e = float(expo.iloc[i]) if hasattr(expo, "iloc") else float(expo[i])
        if usar_caixa and i < len(taxa_caixa_aa):
            t = float(taxa_caixa_aa.iloc[i])
            # taxa aa -> fator diario
            f = (1.0 + t) ** (1.0 / dias_ano) if (1.0 + t) > 0 else 1.0
            r_cx = f - 1.0
        else:
            r_cx = 0.0
        # retorno efetivo: equity na exposicao, caixa no resto (composto simples)
        rend = e * r + (1.0 - e) * r_cx
        cap *= (1.0 + rend)
        out.append(cap)
    return pd.Series(out, index=ret.index)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7/financial")
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="PETR4,VALE3,ITUB4,BBAS3,WEGE3")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ativos = [a.strip() for a in args.ativos.split(",") if a.strip()]
    P = _painel(ativos, args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    P.index = pd.to_datetime(P.index)  # evita warning de date object
    print(f"painel {P.shape[0]}x{P.shape[1]}")

    # referencia de caixa: Meta Selic (432) em fracao decimal
    try:
        meta = fetch_sgs(432, args.ini, args.fim)
        s_meta = pd.Series({d: float(v) for d, v in meta}).sort_index()
        s_meta.index = pd.to_datetime(s_meta.index)
        if len(s_meta) and s_meta.abs().max() > 1.0:
            s_meta = s_meta / 100.0
        taxa_caixa = s_meta.reindex(P.index).ffill().bfill()
    except Exception:
        taxa_caixa = pd.Series(0.0, index=P.index)

    estrat = {
        "sma_20_60": lambda: _sinal_sma(P, 20, 60),
        "momentum_60": lambda: _sinal_momentum(P, 60),
        "reversao_20": lambda: _sinal_reversao(P, 20),
        "mom_risco_60": lambda: _sinal_mom_risco(P, 60, 20),
    }
    custo = 0.002  # 20 bps por rotacao (realista)
    linhas = []
    for nome, fn in estrat.items():
        sinal = fn()
        ret_nova, expo, _ = _backtest(P, sinal, custo, taxa_caixa, use_nova=True)
        eq_nova = _equity_com_caixa(ret_nova, expo, taxa_caixa, usar_caixa=True)
        ret_antiga, expo_a, _ = _backtest(P, sinal, 0.0, taxa_caixa, use_nova=False)
        eq_antiga = _equity_com_caixa(ret_antiga, expo_a, taxa_caixa, usar_caixa=False)
        # mercado proxy: carteira iguais retegoria (retorno bruto)
        rets = P.pct_change(fill_method=None).fillna(0.0)
        mkt = rets.mean(axis=1)
        n = min(len(eq_nova), len(mkt))
        ab = alfa_beta(eq_nova.pct_change().fillna(0.0).values[:n],
                    mkt.pct_change().fillna(0.0).values[:n], rf=0.0)
        mn = medir_tudo(eq_nova.pct_change().fillna(0.0).values,
                    benchmark=mkt.pct_change().fillna(0.0).values[:n] if len(mkt)>1 else None,
                    mercados=mkt.pct_change().fillna(0.0).values[:n] if len(mkt)>1 else None,
                    rf=0.0, equity=eq_nova.values)
        ma = medir_tudo(eq_antiga.pct_change().fillna(0.0).values, equity=eq_antiga.values)
        linhas.append({
            "estrategia": nome,
            "nova_acc": float(eq_nova.iloc[-1] - 1), "antiga_acc": float(eq_antiga.iloc[-1] - 1),
            "nova_sharpe": mn.get("sharpe"), "antiga_sharpe": ma.get("sharpe"),
            "nova_mdd": mn.get("max_drawdown"), "antiga_mdd": ma.get("max_drawdown"),
            "alfa_vs_mkt_anual": ab.get("alfa_anualizado"), "beta": ab.get("beta"),
            "exposicao_media": float(expo.mean()),
            "tempo_fora": float((expo <= 0).mean()),
        })

    print("\nReavaliacao FBB (NOVA vs ANTIGA):")
    for l in linhas:
        print(f"  {l['estrategia']:16s} nova_acc={l['nova_acc']:+.3f} antiga_acc={l['antiga_acc']:+.3f} "
              f"nova_sharpe={l['nova_sharpe']:.2f} alfa_anual={l['alfa_vs_mkt_anual']:+.4f} "
              f"exp_med={l['exposicao_media']:.2f} fora={l['tempo_fora']:.2f}")

    doc = os.path.join(args.out, "STRATEGY_REEVALUATION.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# STRATEGY_REEVALUATION.md — CAMP-FBB (ETAPA 22/35)\n\n")
        fh.write("Dados: preco bruto COTAHIST (sem proventos/eventos corretidos — "
                 "DATA_INTEGRITY.md). Caixa: Meta Selic (432) como referencia, "
                 "NAO e rendimento recebido. Custo nova = 20bps/troca. "
                 "ANTIGA = sem custos/sem caixa.\n\n")
        fh.write("| estrategia | nova_acc | antiga_acc | nova_sharpe | antiga_sharpe | "
                "nova_mdd | alfa_anual | beta | exp_media | fora |\n|---|---|---|---|---|---|---|---|---|\n")
        for l in linhas:
            fh.write(f"| {l['estrategia']} | {l['nova_acc']:+.4f} | {l['antiga_acc']:+.4f} | "
                     f"{l['nova_sharpe']:.2f} | {l['antiga_sharpe']:.2f} | "
                     f"{l['nova_mdd']:+.4f} | {l['alfa_vs_mkt_anual']:+.4f} | "
                     f"{l['beta']:.2f} | {l['exposicao_media']:.2f} | {l['tempo_fora']:.2f} |\n")
        fh.write("\nDiferencas nova-velha devem ser explicadas por custos, remuneracao "
                 "de caixa, exposicao/temporada-fora e metricas de risco/alfa.\n")
    with open(os.path.join(args.out, "strategy_reeval.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
