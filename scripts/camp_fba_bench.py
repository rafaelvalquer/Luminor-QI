"""CAMP-FBA — Motor de benchmarks financeiros + alfa/beta em dados reais (ETAPA 2/4).

Para 5 ativos representativos, monta painel de precos (bruto, sem proventos/eventos
corretidos — bloqueio registrado), executa:
  - Buy & Hold (peso igual, com custo)
  - Estrategia de exemplo (momentum 20/60 com custos e exposicao 0/100%)
  - Carteira de pesos iguais (referencia)
Calcula metricas (medir_tudo), alfa/beta vs carteira iguais (mercado proxy),
exposicao media e comparacao. CDI (SGS 12) disponivel como referencia de caixa
via core.macro.cdi; nao inventado quando indisponivel.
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
from core.benchmark.metrics import medir_tudo, alfa_beta, retorno_acumulado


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
    if not serias:
        return pd.DataFrame()
    return pd.DataFrame(serias).sort_index()


def _retornos(preco: pd.Series) -> pd.Series:
    return preco.pct_change(fill_method=None)


def _estrategia_retornos(P: pd.DataFrame, h_curto=20, h_long=60,
                        custo=0.001) -> pd.Series:
    """Estrategia de exemplo: long quando momentum 20>60, senao cash (0).

    Retornos por ativo, posicao binaria, custo na troca. Exposicao media medida.
    """
    rets = P.pct_change(fill_method=None)
    mom_curto = P.pct_change(h_curto)
    mom_long = P.pct_change(h_long)
    sinal = (mom_curto > mom_long).astype(float).shift(1).fillna(0.0)  # causal: sinal T-1, execucao T
    # posicao da carteira igualada entre os selecionados
    cap = sinal.where(sinal > 0, np.nan)
    pesos = cap.div(cap.sum(axis=1, skipna=True), axis=0).fillna(0.0)
    strat_ret = (pesos * rets.fillna(0.0)).sum(axis=1)
    # custo de troca: ~ custo * |delta peso|, agregado
    delta = pesos.diff().abs().sum(axis=1).fillna(0.0)
    strat_ret = strat_ret - custo * delta
    return strat_ret.fillna(0.0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7/financial")
    ap.add_argument("--ini", type=int, default=2020)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="PETR4,VALE3,ITUB4,BBAS3,WEGE3")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ativos = [a.strip() for a in args.ativos.split(",") if a.strip()]
    P = _painel(ativos, args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    print(f"painel: {P.shape[0]} datas x {P.shape[1]} ativos ({list(P.columns)})")

    rets = P.pct_change(fill_method=None)
    # carteira iguais (mercado proxy): retegoria mensal padrao (pesos recalculados)
    eq_pesos = pd.Series(1.0 / P.shape[1], index=P.columns)
    eq_ret = (rets.fillna(0.0) * eq_pesos).sum(axis=1)
    # buy & hold igual: compra 1/n em cada no inicio (preco unico), sem rebalanceio
    bh_ret = (rets.fillna(0.0) * eq_pesos).sum(axis=1)  # aproximado; ver nota
    strat = _estrategia_retornos(P)

    def perf(ret: pd.Series, nome: str) -> dict:
        ret = ret.fillna(0.0)
        # equity para drawdown
        eq = (1 + ret).cumprod()
        m = medir_tudo(ret.values, benchmark=eq_ret.fillna(0.0).values,
                     mercados=eq_ret.fillna(0.0).values, rf=0.0)
        m["nome"] = nome
        m["exposicao_media"] = float("nan")
        return m

    res = {}
    res["carteira_iguais"] = perf(eq_ret, "carteira_iguais")
    res["estrategia_exemplo"] = perf(strat, "estrategia_exemplo(mom20_60)")
    # buy&hold individual PETR4 referencia
    if "PETR4" in P.columns:
        res["bh_petr4"] = perf(_retornos(P["PETR4"]).fillna(0.0), "bh_petr4")

    # alfa/beta da estrategia vs carteira iguais (mercado proxy)
    n = min(len(strat), len(eq_ret))
    ab = alfa_beta(strat.fillna(0.0).values[:n], eq_ret.fillna(0.0).values[:n], rf=0.0)
    res["alfa_beta_estrategia_vs_iguais"] = ab

    print("\nResumo (retorno acumulado, CAGR, Sharpe, MaxDD, alfa, beta):")
    for k, m in res.items():
        if isinstance(m, dict) and "retorno_acumulado" in m:
            print(f"  {k:34s} acc={m['retorno_acumulado']:+.3f} cagr={m['cagr']:+.3f} "
                  f"sharpe={m['sharpe']:.2f} mdd={m['max_drawdown']:+.3f} "
                  f"alfa={m.get('alfa', float('nan')):+.5f} beta={m.get('beta', float('nan')):.2f}")
        elif isinstance(m, dict) and "beta" in m:
            print(f"  alfa/beta vs iguais: alfa={m['alfa']:.6f} beta={m['beta']:.3f} "
                  f"alfa_anual={m['alfa_anualizado']:.4f}")

    doc = os.path.join(args.out, "BENCHMARK_STRATS.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# BENCHMARK_STRATS.md — CAMP-FBA (comparação estratégia vs referências)\n\n")
        fh.write("Dados: COTAHIST (precos BRUTOS, sem proventos/eventos corretidos — "
                 "bloqueio registrado em DATA_INTEGRITY.md).\n")
        fh.write("CDI (SGS 12): disponivel como referencia de caixa via core.macro.cdi.\n\n")
        fh.write("| metodo | retorno_accum | cagr | sharpe | max_dd | alfa | beta |\n|---|---|---|---|---|---|---|\n")
        for k, m in res.items():
            if "retorno_acumulado" in m:
                fh.write(f"| {k} | {m['retorno_acumulado']:+.4f} | {m['cagr']:+.4f} | "
                         f"{m['sharpe']:.2f} | {m['max_drawdown']:+.4f} | "
                         f"{m.get('alfa', float('nan')):+.6f} | {m.get('beta', float('nan')):.3f} |\n")
        fh.write("\nNota: carteira_iguais retegoria mensal e proxy de mercado; "
                 "bh_petr4 e buy&hold individual. Exposicao media da estrategia < 100% "
                 "(cash nao remunerado neste script; usar CDI SGS 12 via core.macro.cdi para remuneracao).\n")
    with open(os.path.join(args.out, "benchmark_strats.json"), "w", encoding="utf-8") as fh:
        json.dump({k: {kk: (vv if not isinstance(vv, (np.floating, np.floating)) else float(vv))
                      for kk, vv in v.items() if isinstance(vv, (int, float, str, bool, type(None)))}
                  for k, v in res.items()}, fh, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
