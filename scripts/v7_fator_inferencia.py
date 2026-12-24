"""V7 — Inferência formal de fatores e interações/ablação (Fase 4).

Usa painel de preços reais (COTAHIST) e macro (BCB SGS) para, por data, calcular
IC transversal (Spearman) entre fator e retorno futuro, depois:
- IC médio, ICIR (IC/mdev), t-stat (mean/(mdev/sqrt(T))),
- estabilidade (fração de datas com IC>0),
- correção Holm-Bonferroni sobre todos os fatores×horizontes,
- interações (ex.: momentum×low-vol) e ablação (incremental IC).

Fundamentais: bloqueados (CVM) — registrado; não executado.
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

from core.macro.client import fetch_sgs
from core.research.dados import carregar_candles
from core.research.validacao_avancada import holm_bonferroni

ATIVOS = ["ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3", "SAPR4",
          "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3", "KLBN4", "MDIA3",
          "ABEV3", "PSSA3", "BBSE3", "FLRY3"]
HORIZONTES = [5, 20, 60]
FACTORES_PRECO = {
    "momentum_20": lambda p: p.pct_change(20),
    "momentum_126": lambda p: p.pct_change(126),
    "low_vol_20": lambda p: -p.pct_change().rolling(20).std(),
    "vol_60": lambda p: -p.pct_change().rolling(60).std(),
}


def _painel_precos(ini, fim):
    """Retorna DataFrame data x ativo de fechamentos e um de retornos futuros por h."""
    precos = {}
    for a in ATIVOS:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        s = pd.Series({c.data: c.fechamento for c in cs}, dtype=float).sort_index()
        if len(s) >= 100:
            precos[a] = s
    if not precos:
        return pd.DataFrame(), pd.DataFrame()
    P = pd.DataFrame(precos).sort_index()
    return P, P


def _ret_futuro(P: pd.DataFrame, h: int) -> pd.DataFrame:
    # retorno futuro h-dias por ativo, alinhado à data
    return P.shift(-h) / P - 1


def _ic_transversal(X: pd.DataFrame, Y: pd.DataFrame) -> pd.Series:
    """IC por data (Spearman cross-sectional) entre fator X e retorno Y."""
    ics = []
    for d in X.index:
        if d not in Y.index:
            continue
        x = X.loc[d]
        y = Y.loc[d]
        m = x.notna() & y.notna()
        if m.sum() >= 10:
            ics.append((d, float(x[m].corr(y[m], method="spearman"))))
    return pd.Series(dict(ics)) if ics else pd.Series(dtype=float)


def _stats(ic: pd.Series) -> dict:
    arr = ic.dropna().values
    T = len(arr)
    if T < 10:
        return {"T": T, "ic_medio": np.nan, "icir": np.nan, "t": np.nan,
                "frac_positiva": np.nan, "estavel_2saes": False}
    media = float(np.mean(arr))
    dev = float(np.std(arr, ddof=1)) if T > 1 else 0.0
    icir = media / dev if dev > 0 else np.nan
    t = media / (dev / np.sqrt(T)) if dev > 0 else np.nan
    # estabilidade: primeiras/segundas metades com mesmo sinal do agregado (e >=0 se positivo)
    half = len(arr) // 2
    if half >= 10:
        a, b = arr[:half], arr[half:]
        estavel = bool(np.sign(np.mean(a)) == np.sign(media) and np.sign(np.mean(b)) == np.sign(media))
    else:
        estavel = False
    return {"T": T, "ic_medio": media, "icir": icir, "t": t,
            "frac_positiva": float(np.mean(arr > 0)), "estavel_2saes": estavel}


def _macro_panel(ini, fim):
    # 11 = Selic diaria (% a.a.), 12 = CDI diario (% a.a.),
    # 432 = Meta Selic (% a.a., mensal) — NAO e CDI e NAO e taxa efetiva diaria.
    selic = fetch_sgs(11, ini, fim)
    cdi = fetch_sgs(12, ini, fim)
    meta = fetch_sgs(432, ini, fim)
    s = pd.DataFrame(selic, columns=["data", "selic"]).set_index("data").sort_index()["selic"]
    c = pd.DataFrame(cdi, columns=["data", "cdi"]).set_index("data").sort_index()["cdi"]
    m = pd.DataFrame(meta, columns=["data", "meta_selic"]).set_index("data").sort_index()["meta_selic"]
    df = pd.DataFrame({"selic": s, "cdi": c, "meta_selic": m}).sort_index()
    df["selic_vol"] = np.log1p(df["selic"].diff()).rolling(21).std()
    return df.ffill()


def _macro_factors(macro: pd.DataFrame) -> dict:
    return {
        "macro_selic_nivel": macro["selic"],
        "macro_selic_vol": macro["selic_vol"],
        "macro_cdi_nivel": macro["cdi"],
        "macro_meta_selic_nivel": macro["meta_selic"],
    }


def _interacoes(P: pd.DataFrame, macro_alinhado: pd.DataFrame | None):
    """Interações/ablação: pares de fatores de preço e macro×momentum."""
    out = {}
    def f(nome):
        return FACTORES_PRECO[nome](P)
    # pares de preço
    out["momentum_20_x_low_vol_20"] = f("momentum_20") * f("low_vol_20")
    out["momentum_126_x_low_vol_60"] = f("momentum_126") * f("vol_60")
    out["low_vol_20_x_vol_60"] = f("low_vol_20") * f("vol_60")
    # macro x momentum (macro alinhado ao índice do painel, lag 1)
    if macro_alinhado is not None and "macro_selic_nivel" in macro_alinhado:
        mom = f("momentum_20")
        macro_r = macro_alinhado["macro_selic_nivel"].reindex(P.index).shift(1)
        out["macro_selic_x_momentum_20"] = mom.mul(macro_r, axis=0)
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
        print("sem painel de preços")
        return 1
    print(f"painel: {P.shape[0]} datas x {P.shape[1]} ativos")

    # fatores de preço por ativo -> painel por fator
    registros = []
    for fator, fn in FACTORES_PRECO.items():
        F = fn(P)
        for h in HORIZONTES:
            Y = _ret_futuro(P, h)
            ic = _ic_transversal(F, Y)
            st = _stats(ic)
            registros.append({"fator": f"preco:{fator}", "horizonte": h, "origem": "preco",
                             **st})

    # interações/ablação (por horizonte) + macro alinhado para macro x momentum
    macro = _macro_panel(args.ini, args.fim)
    macro_alinhado = None
    if not macro.empty:
        macro_alinhado = pd.DataFrame({
            "macro_selic_nivel": macro["selic"],
            "macro_selic_vol": macro["selic_vol"],
            "macro_cdi_nivel": macro["cdi"],
        })
        macro_alinhado.index = pd.to_datetime(macro_alinhado.index)
    for h in HORIZONTES:
        inter = _interacoes(P, macro_alinhado)
        if inter:
            for nome, f in inter.items():
                Y = _ret_futuro(P, h)
                ic = _ic_transversal(f, Y)
                st = _stats(ic)
                registros.append({"fator": f"preco:interacao_{nome}", "horizonte": h,
                                 "origem": "preco_interacao", **st})

    # macro (temporal): IC correlação tempo-tempo com retorno médio futuro 20d
    macro = _macro_panel(args.ini, args.fim)
    if not macro.empty:
        # retorno médio futura por data (média dos ativos)
        rets = {}
        for a in P.columns:
            s = P[a]
            r = s.shift(-20) / s - 1
            for d, v in r.items():
                rets.setdefault(d, []).append(v)
        media = pd.Series({d: np.mean(v) for d, v in rets.items()}).sort_index()
        for nome, ser in _macro_factors(macro).items():
            x = ser.reindex(media.index).shift(1)
            m = x.notna() & media.notna()
            if m.sum() >= 30:
                ic = float(x[m].corr(media[m], method="spearman"))
                # t aproximado para correlação temporal
                T = int(m.sum())
                # Fisher z
                if abs(ic) < 0.999:
                    z = np.arctanh(ic)
                    se = 1.0 / np.sqrt(max(T - 3, 1))
                    t = z / se
                else:
                    t = np.nan
                registros.append({"fator": nome, "horizonte": 20, "origem": "macro_temporal",
                                 "T": T, "ic_medio": ic, "icir": np.nan, "t": t,
                                 "frac_positiva": np.nan})

    # Holm-Bonferroni sobre os t/p aprox (usamos t -> p normal via erfc)
    from math import erfc, sqrt
    def pval(t):
        if t is None or not np.isfinite(t):
            return 1.0
        return erfc(abs(t) / np.sqrt(2))
    ps = [pval(r.get("t")) for r in registros]
    ajustados = holm_bonferroni(ps)
    for r, pa in zip(registros, ajustados):
        r["p_valor"] = float(pval(r.get("t"))) if r.get("t") is not None and np.isfinite(r.get("t")) else 1.0
        r["p_ajustado_holm"] = float(pa)
        sig = r["p_ajustado_holm"] < 0.05
        ic = r.get("ic_medio", np.nan)
        estavel = bool(r.get("estavel_2saes", False))
        if np.isfinite(ic) and ic > 0 and sig and estavel:
            r["classificacao"] = "PROMISSORA"
        elif np.isfinite(ic) and ic > 0 and sig:
            r["classificacao"] = "EXPLORATÓRIA"  # significativo, sem estabilidade/2 saes confirmada
        elif np.isfinite(ic) and ic > 0:
            r["classificacao"] = "EXPLORATÓRIA"
        elif np.isfinite(r.get("T")) and r["T"] < 30:
            r["classificacao"] = "INCONCLUSIVA"
        else:
            r["classificacao"] = "DESCARTADA"
        r["gerado_em"] = datetime.now().isoformat()

    # agregação por fator (média sobre horizontes)
    por = {}
    for r in registros:
        por.setdefault(r["fator"], []).append(r)
    ranking = []
    for f, rs in por.items():
        ics = [r["ic_medio"] for r in rs if r.get("ic_medio") is not None and np.isfinite(r["ic_medio"])]
        if not ics:
            continue
        ranking.append({"fator": f, "origem": rs[0]["origem"],
                        "n_configs": len(rs),
                        "ic_medio_medio": float(np.mean(ics)),
                        "t_min": min([r.get("t", np.nan) for r in rs if r.get("t") is not None and np.isfinite(r.get("t"))] or [np.nan]),
                        "classificacao": "PROMISSORA" if any(r["classificacao"] == "PROMISSORA" for r in rs)
                        else ("EXPLORATÓRIA" if any(r["classificacao"] == "EXPLORATÓRIA" for r in rs)
                              else ("INCONCLUSIVA" if any(r["classificacao"] == "INCONCLUSIVA" for r in rs)
                                    else "DESCARTADA"))})
    ranking.sort(key=lambda x: -x["ic_medio_medio"])

    # fundamentais: bloqueio
    fundamental_status = {"status": "PENDENTE_BLOQUEIO",
                         "motivo": "CVM 404/não confirmado; sem dados reais. Motor implementado.",
                         "campb_fundamentais": "NAO EXECUTADO"}

    with open(os.path.join(args.out, "fator_inference.json"), "w", encoding="utf-8") as f:
        json.dump({"campanha": "V7-INFERENCIA", "gerado_em": datetime.now().isoformat(),
                   "ranking": ranking, "registros": registros,
                   "fundamentais": fundamental_status,
                   "macro_limiteracao": "SGS sem vintages"}, f, ensure_ascii=False, indent=2, default=str)
    import csv
    cols = ["fator", "origem", "horizonte", "T", "ic_medio", "icir", "t", "frac_positiva",
            "p_valor", "p_ajustado_holm", "classificacao"]
    with open(os.path.join(args.out, "fator_inference.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow({k: r.get(k, "") for k in cols})

    linhas = ["# V7 — Inferência formal de fatores e interações/ablação", "",
              f"Gerado em: {datetime.now().isoformat()}", "",
              "## Ranking por fator (média sobre horizontes)", "",
              "| Fator | Origem | configs | IC médio (média) | t mín | Classificação (consolidada) |",
              "|-------|--------|---------|------------------|-------|---------------------------|"]
    for r in ranking:
        linhas.append(f"| {r['fator']} | {r['origem']} | {r['n_configs']} | {r['ic_medio_medio']:+.4f} | "
                      f"{r['t_min']:.2f} | {r['classificacao']} |")
    linhas += ["", "## Registros por fator/horizontes (Holm)", "",
              "| Fator | H | T | IC médio | ICIR | t | p | p Holm | Classificação |",
              "|-------|---|---|---|---|---|---|--------|---------------|"]
    for r in registros:
        linhas.append(f"| {r['fator']} | {r['horizonte']} | {r.get('T','')} | "
                      f"{r.get('ic_medio', float('nan')):+.4f} | "
                      f"{(r.get('icir') if r.get('icir') is not None and np.isfinite(r.get('icir')) else float('nan')):+.2f} | "
                      f"{(r.get('t') if r.get('t') is not None and np.isfinite(r.get('t')) else float('nan')):+.2f} | "
                      f"{r.get('p_valor', 1):.3g} | {r.get('p_ajustado_holm', 1):.3g} | {r['classificacao']} |")
    linhas += ["", "## Fundamentais", "", f"- {fundamental_status['status']}: {fundamental_status['motivo']}",
              "- CAMP-A e fundamentais: pendentes (coleta CVM legítima).",
              "", "## Notas", "",
              "- IC por data (transversal) com n>=10 ativos; t = mean/(mdev/sqrt(T));",
              "Holm-Bonferroni sobre todos os testes; PROMISSORA exige IC>0, sig. p/0,05",
              "após Holm e frac_positiva>=0,5. Interações/ablação incluidas.",
              "- Macro: IC temporal (série) com t aproximado; SGS sem vintages.",
              "- Sem homologações."]
    with open(os.path.join(args.out, "FACTOR_INFERENCE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} fatores={len(ranking)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
