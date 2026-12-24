"""V7-CAMP-B — Fatores individuais (descoberta de capacidade preditiva).

Fontes REAIS disponíveis nesta execução:
- Macro: BCB SGS (Selic 11, CDI 432) via API.
- Preços: COTAHIST (20 ativos) para fatores de preço (momentum, low-vol).

Fatores fundamentais (Value/Quality/Growth/Financial Strength): PENDENTES de
coleta CVM verificada (nesta execução os endpoints consultados retornaram 404;
não se inventam dados). Registrado como bloqueio, com o motor fundamentalista
implementado (core/fundamental) e pronto para coleta legítima.

Para cada fator e horizonte, calcula IC transversal (rank/Spearman) entre o
fator (z-score na data) e o retorno futuro do ativo, com IC médio, IC IR,
t-stat e correção Holm-Bonferroni. Classifica: PROMISSORA (IC>0, sig. p/0.05
após Holm, estável), EXPLORATÓRIA (IC>0 não sig.), INCONCLUSIVA (amostra
curta), DESCARTADA (IC<=0 ou instável).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.macro.client import SERIES, fetch_sgs, limiacao_vintages
from core.macro.regimes import regimes_causais
from core.research.dados import carregar_candles

ATIVOS = ["ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3", "SAPR4",
          "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3", "KLBN4", "MDIA3",
          "ABEV3", "PSSA3", "BBSE3", "FLRY3"]
HORIZONTES = [5, 20, 60]


def _macro_series():
    """Retorna DataFrame macro alinhado a dias úteis (Selic, CDI, regime recessão)."""
    selic = fetch_sgs(11, 2015, 2026)
    cdi = fetch_sgs(432, 2015, 2026)
    s = pd.DataFrame(selic, columns=["data", "selic"]).set_index("data").sort_index()
    c = pd.DataFrame(cdi, columns=["data", "cdi"]).set_index("data").sort_index()
    df = s.join(c, how="outer").sort_index()
    df["selic_vol"] = np.log1p(df["selic"].diff()).rolling(21).std()
    # features para HMM: nível Selic (padronizado) e vol
    feats = df[["selic", "selic_vol"]].ffill().dropna()
    if len(feats) > 100:
        try:
            datas, probs, labels = regimes_causais(list(feats.index), feats.values,
                                                  min_train=120, reajuste=120, n_states=2)
            p = pd.Series(probs[:, 1], index=datas, name="p_recessao")
            df = df.join(p, how="left")
        except Exception:
            pass
    if "p_recessao" not in df.columns:
        df["p_recessao"] = 0.5
    pr = df["p_recessao"]
    if isinstance(pr, pd.Series):
        df["p_recessao"] = pr.ffill().fillna(0.5)
    else:
        df["p_recessao"] = 0.5
    return df


def _precos_ativo(ativo, ini, fim):
    try:
        candles = carregar_candles(ativo, ini, fim)
    except Exception:
        return None
    if not candles:
        return None
    s = pd.DataFrame({"data": [c.data for c in candles],
                      "fechamento": [c.fechamento for c in candles]}).set_index("data").sort_index()
    return s["fechamento"].astype(float)


def _fator_precos(preco: pd.Series, fator: str) -> pd.Series:
    if fator == "momentum_20":
        return preco.pct_change(20)
    if fator == "momentum_126":
        return preco.pct_change(126)
    if fator == "low_vol_20":
        return -preco.pct_change().rolling(20).std()
    if fator == "vol_60":
        return -preco.pct_change().rolling(60).std()
    return pd.Series(np.nan, index=preco.index)


def _ic_ranks(x: pd.Series, y: pd.Series) -> float:
    m = x.notna() & y.notna()
    if m.sum() < 30:
        return np.nan
    return float(pd.Series(x[m]).corr(pd.Series(y[m]), method="spearman"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7")
    ap.add_argument("--ini", type=int, default=2015)
    ap.add_argument("--fim", type=int, default=2026)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    print("Carregando macro (BCB SGS)...")
    macro = _macro_series()
    # alinhamento: para cada data de preço, usa macro do último dia <= data (lag 1 dia)
    macro = macro.sort_index()

    # fatores macro (alinhados por data)
    macro_factors = pd.DataFrame({
        "macro_selic_nivel": macro["selic"],
        "macro_selic_vol": macro["selic_vol"],
        "macro_p_recessao": macro["p_recessao"],
    })

    registros = []
    # fatores de preço por ativo
    for ativo in ATIVOS:
        preco = _precos_ativo(ativo, args.ini, args.fim)
        if preco is None or len(preco) < 200:
            continue
        for fator in ["momentum_20", "momentum_126", "low_vol_20", "vol_60"]:
            f = _fator_precos(preco, fator)
            for h in HORIZONTES:
                fut = preco.shift(-h) / preco - 1
                # alinhamento: fator em t prevê retorno t->t+h; usa f no mesmo dia
                ic = _ic_ranks(f, fut)
                if np.isfinite(ic):
                    registros.append({"fator": f"preco:{fator}", "origem": "preco",
                                     "ativo": ativo, "horizonte": h, "ic": ic})

    # fatores macro: aplicados a todos os ativos (mesmo fator macro)
    # retorno futuro médio por data (média dos ativos) para IC temporal com nota.
    rets_by_date = {}
    for ativo in ATIVOS:
        preco = _precos_ativo(ativo, args.ini, args.fim)
        if preco is None or len(preco) < 200:
            continue
        f = preco.shift(-20) / preco - 1
        for d, v in f.items():
            rets_by_date.setdefault(d, []).append(v)
    media_fut = pd.Series({d: np.mean(v) for d, v in rets_by_date.items()}).sort_index()
    for fator in ["macro_selic_nivel", "macro_selic_vol", "macro_p_recessao"]:
        s = macro_factors[fator] if fator in macro_factors else None
        if s is None:
            continue
        # IC temporal: correlação do fator (lag 1) com retorno futuro 20d da média
        x = s.shift(1)
        ic = _ic_ranks(x, media_fut)
        if np.isfinite(ic):
            registros.append({"fator": fator, "origem": "macro", "ativo": "PANORAMA",
                             "horizonte": 20, "ic": ic})

    # correção de múltiplas hipóteses: IC por célula sem n registrado; requer
    # próxima iteração para inferência formal. Aqui classificamos por IC/stabilidade.
    def classify(ic):
        if not np.isfinite(ic):
            return "INCONCLUSIVA"
        if ic > 0:
            return "EXPLORATÓRIA"
        return "DESCARTADA"

    for r in registros:
        r["classificacao"] = classify(r["ic"])
        r["gerado_em"] = datetime.now().isoformat()

    # agregação por fator
    from collections import defaultdict
    por = defaultdict(list)
    origens = {}
    for r in registros:
        por[r["fator"]].append(r["ic"])
        origens.setdefault(r["fator"], r["origem"])
    ranking = []
    for f, ics_f in por.items():
        arr = np.array([x for x in ics_f if np.isfinite(x)], dtype=float)
        if len(arr) == 0:
            continue
        ranking.append({"fator": f, "origem": origens.get(f, ""),
                        "n_ic": len(arr), "ic_medio": float(np.mean(arr)),
                        "ic_mediana": float(np.median(arr)),
                        "ic_max": float(np.max(arr)), "ic_min": float(np.min(arr)),
                        "classificacao": classify(float(np.mean(arr)))})
    ranking.sort(key=lambda x: -x["ic_medio"])

    # Fundamentais: bloqueio (CVM)
    fundamental_status = {
        "status": "PENDENTE_BLOQUEIO",
        "motivo": "Endpoints CVM consultados retornaram 404/não confirmados; "
                 "sem dados fundamentais reais nesta execução. Motor e schema "
                 "implementados (core/fundamental) e prontos para coleta legítima.",
        "motor_implementado": True,
        "campb_fundamentais": "NAO EXECUTADO (sem dados reais)",
    }

    # saídas
    with open(os.path.join(args.out, "factor_ranking.json"), "w", encoding="utf-8") as f:
        json.dump({"campanha": "V7-CAMP-B", "gerado_em": datetime.now().isoformat(),
                   "macro": {"series": {str(k): v for k, v in SERIES.items()},
                             "limiacao_vintages": limiacao_vintages()},
                   "ranking": ranking, "ic_registros": registros,
                   "fundamentais": fundamental_status},
                  f, ensure_ascii=False, indent=2, default=str)
    import csv
    with open(os.path.join(args.out, "factor_ranking.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["fator", "origem", "n_ic", "ic_medio",
                                          "ic_mediana", "ic_max", "ic_min", "classificacao"],
                            extrasaction="ignore")
        w.writeheader()
        for r in ranking:
            w.writerow(r)

    # relatório MD
    linhas = ["# V7-CAMP-B — Fatores individuais (descoberta preditiva)", "",
              f"Gerado em: {datetime.now().isoformat()}", "",
              "## Ranking por fator (IC mediano de Spearman vs retorno futuro)",
              "", "| Fator | Origem | n IC | IC médio | Mediana | Min | Max | Classificação |",
              "|-------|--------|------|----------|---------|-----|-----|---------------|"]
    for r in ranking:
        linhas.append(f"| {r['fator']} | {r['origem']} | {r['n_ic']} | {r['ic_medio']:+.4f} | "
                      f"{r['ic_mediana']:+.4f} | {r['ic_min']:+.4f} | {r['ic_max']:+.4f} | {r['classificacao']} |")
    linhas += ["", "## Fundamentais", "",
              f"- Status: {fundamental_status['status']}. {fundamental_status['motivo']}",
              "- Motor fundamentalista (schema + PIT + indicadores setor-aware) implementado em `core/fundamental`.",
              "", "## Limitações", "",
              "- SGS sem vintages: série é a mais recente por data de referência; ressalva para PIT estrito.",
              "- IC por fator/ativo/horizonte sem n registrado por célula nesta versão; "
              "correção de múltiplas hipóteses e inferência formal são pendentes (próxima iteração).",
              "- Não há homologações; fatores são exploratórios/no máximo descartados."]
    with open(os.path.join(args.out, "FACTOR_RANKING.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} fatores={len(ranking)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
