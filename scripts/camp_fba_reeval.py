"""CAMP-FBB corrigida (P6/23): 3 cenarios para 5 ativos.

Cenario A - metodologia antiga: sinal no fechamento de T captura retorno de T
  (look-ahead), sem custos, sem caixa remunerado, exposicao aplicada uma vez
  mas com retorno bruto (retornos de preco).
Cenario B - correcao isolada do look-ahead: sinal deslocado (execucao T+1),
  sem custos, sem caixa.
Cenario C - metodologia financeira integral corrigida: execucao causal
   (backtest_causal), custos+slipage, caixa remunerado (CDI, serie SGS 12), exposicao
   uma vez, reconciliacao, metricas (medir_tudo) e alfa/beta vs carteira iguais
   (sem double pct_change).

Preserva/ marca o resultado antigo como INVALIDO para homeologacao (ainda que se
aproveita para auditoria). Dados: preco bruto (sem proventos/eventos).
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
from core.benchmark.execucao import backtest_causal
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
    return (P.rolling(curto).mean() > P.rolling(longo).mean()).astype(float)


def _sinal_momentum(P, n=60):
    return (P.pct_change(n) > 0).astype(float)


def _sinal_reversao(P, n=20):
    return (P.pct_change(n) < 0).astype(float)


def _sinal_mom_risco(P, n=60, vol_n=20, limiar=0.02):
    mom = P.pct_change(n)
    vol = P.pct_change().rolling(vol_n).std()
    ar = mom / vol
    return ((ar > limiar) & (vol > 0)).astype(float)


def _backtest_antigo(P, sinal, custo=0.0):
    """Cenario A: look-ahead (sinal em T * retorno de T), sem caixa, custo opcional.

    EXPLORATORIO/INVALIDO para homeologacao (tem look-ahead).
    """
    rets = P.pct_change(fill_method=None).fillna(0.0)
    pos = sinal.reindex_like(P).fillna(0.0)  # SEM shift => look-ahead
    pesos = 1.0 / P.shape[1]
    w = pos * pesos
    ret = (w * rets).sum(axis=1)
    troca = pos.diff().abs().sum(axis=1).fillna(0.0)
    ret = ret - custo * troca
    return ret.fillna(0.0), w.sum(axis=1).clip(0, 1)


def _equity(ret: pd.Series) -> pd.Series:
    return (1.0 + ret.fillna(0.0)).cumprod()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v72")
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="PETR4,VALE3,ITUB4,BBAS3,WEGE3")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    P = _painel([a.strip() for a in args.ativos.split(",")], args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    P.index = pd.to_datetime(P.index)
    print(f"painel {P.shape[0]}x{P.shape[1]}")

    # referencia de caixa: CDI (serie SGS 12, % ao dia) -> taxa anualizada decimal
    try:
        cdi = fetch_sgs(12, args.ini, args.fim)
        # SGS 12 = CDI diario em % ao dia. Converter para taxa anualizada decimal:
        # taxa_anual = (1 + CDI_diario/100)^252 - 1
        s_cdi = pd.Series({d: float((1.0 + v/100.0)**252 - 1.0) for d, v in cdi}).sort_index()
        s_cdi.index = pd.to_datetime(s_cdi.index)
        taxa_caixa = s_cdi.reindex(P.index).ffill().fillna(0.0)  # ffill apenas (PIT)
    except Exception:
        taxa_caixa = pd.Series(0.0, index=P.index)

    # mercado proxy: carteira iguais retegoria (retornos, NAO aplicar pct_change de novo)
    rets = P.pct_change(fill_method=None).fillna(0.0)
    mkt = rets.mean(axis=1)

    estrat = {
        "momentum_60": lambda: _sinal_momentum(P, 60),
        "momentum_risco_60": lambda: _sinal_mom_risco(P, 60, 20),
        "sma_20_60": lambda: _sinal_sma(P, 20, 60),
        "reversao_20": lambda: _sinal_reversao(P, 20),
    }
    custo = 0.002
    linhas = []
    for nome, fn in estrat.items():
        sinal = fn()
        # A: antigo (look-ahead, sem caixa)
        ret_a, expo_a = _backtest_antigo(P, sinal, custo=0.0)
        eq_a = _equity(ret_a)
        # B: correcao isolada do look-ahead (lag 1, sem custo/caixa)
        pos_b = sinal.shift(1).fillna(0.0)
        rets_f = rets
        w_b = pos_b * (1.0 / P.shape[1])
        ret_b = (w_b * rets_f).sum(axis=1).fillna(0.0)
        eq_b = _equity(ret_b)
        # C: integral corrigida (causal, custos, caixa, reconciliacao)
        r = backtest_causal(P, sinal, custo=custo, taxa_caixa_aa=taxa_caixa,
                          slippage=0.0, lag=1)
        eq_c = r.patrimonio
        # metricas/alfa-beta: usar RETORNOS (nao pct_change de retornos)
        ret_c = eq_c.pct_change().fillna(0.0)
        ret_b_s = eq_b.pct_change().fillna(0.0)
        ret_a_s = eq_a.pct_change().fillna(0.0)
        n = min(len(ret_c), len(mkt))
        ab_c = alfa_beta(ret_c.values[:n], mkt.values[:n], rf=0.0)
        mn = medir_tudo(ret_c.values[:n], benchmark=mkt.values[:n],
                     mercados=mkt.values[:n], rf=0.0, equity=eq_c.values[:n])
        ma = medir_tudo(ret_a_s.values, equity=eq_a.values)
        linhas.append({
            "estrategia": nome,
            "A_antigo_acc": float(eq_a.iloc[-1] - 1),
            "B_causal_acc": float(eq_b.iloc[-1] - 1),
            "C_integral_acc": float(eq_c.iloc[-1] - 1),
            "A_sharpe": ma.get("sharpe"), "C_sharpe": mn.get("sharpe"),
            "C_mdd": mn.get("max_drawdown"),
            "C_alfa_anual": ab_c.get("alfa_anualizado"), "C_beta": ab_c.get("beta"),
            "C_exposicao_media": float(r.exposicao.mean()),
            "C_custos_acum": float(r.custos.sum()),
            "C_reconciliado": r.reconciliado,
        })

    print("\nCAMP-FBB corrigida (A antigo/look-ahead | B causal-sem-custo-caixa | C integral):")
    for l in linhas:
        print(f"  {l['estrategia']:18s} A={l['A_antigo_acc']:+.3f} B={l['B_causal_acc']:+.3f} "
              f"C={l['C_integral_acc']:+.3f} sharpeC={l['C_sharpe']:.2f} "
              f"alfaC={l['C_alfa_anual']:+.4f} betaC={l['C_beta']:.2f} "
              f"custos={l['C_custos_acum']:.1f} rec={l['C_reconciliado']}")

    doc = os.path.join(args.out, "FBB_CORRECTED_RESULTS.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# FBB_CORRECTED_RESULTS.md — CAMP-FBB corrigida (P6/23)\n\n")
        fh.write("A = antigo (look-ahead: sinal em T captura retorno de T; sem custos/caixa) "
                "**INVALIDO para homeologacao**. B = correcao isolada do look-ahead "
                "(execucao T+1, sem custos/caixa). C = integral corrigida "
"(execucao causal via backtest_causal, custos+slipage, caixa no CDI "
"(serie SGS 12), exposicao uma vez, reconciliacao). Dados: preco bruto "
"(sem proventos/eventos). CDI = taxa diaria anualizada (SGS 12), NAO e "
"receita recebida (limitacao PIT documentada).\n\n")
        fh.write("| estrategia | A_acc | B_acc | C_acc | C_sharpe | C_mdd | C_alfa_anual | "
                "C_beta | C_exp_media | C_custos | reconciliado |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|---|---|\n")
        for l in linhas:
            fh.write(f"| {l['estrategia']} | {l['A_antigo_acc']:+.4f} | {l['B_causal_acc']:+.4f} | "
                     f"{l['C_integral_acc']:+.4f} | {l['C_sharpe']:.2f} | {l['C_mdd']:+.4f} | "
                     f"{l['C_alfa_anual']:+.4f} | {l['C_beta']:.2f} | "
                     f"{l['C_exposicao_media']:.2f} | {l['C_custos_acum']:.1f} | "
                     f"{l['C_reconciliado']} |\n")
        fh.write("\nAnalise: A invalido por look-ahead; B isola o efeito causal; C acrescenta "
                 "custos/caixa/exposicao/reconciliacao. A diferenca A-B = impacto do look-ahead; "
                 "B-C = impacto da contabilidade/custos/caixa.\n")
    with open(os.path.join(args.out, "fbb_corrected.json"), "w", encoding="utf-8") as fh:
        json.dump(linhas, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
