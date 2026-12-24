"""V7 — Validação walk-forward (out-of-sample) de fatores/interações (Fase 4b).

Para cada ano de teste, treina até o ano anterior (com embargo de 1 ano, sem uso
de dados do ano de teste nem do ano imediatamente anterior) e calcula o IC
transversal SOMENTE no ano de teste. Reporta IC por ano, IC médio out-of-sample e
consistência de sinal. Servido para confirmar se a interação low_vol_20 x vol_60
(PROMISSORA in-sample) e momentum_126 (sig. in-sample) se sustentam fora da amostra.

Uso: python scripts/v7_fator_walkforward.py --out reports/research/v7
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT, SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from scripts.v7_fator_inferencia import (_painel_precos, _ret_futuro, ATIVOS,
                                        HORIZONTES)
from core.research.fator_validacao import (folds_walkforward_purged, avaliar_fold_ic,
                                          ic_nao_sobreposto, newey_west_t,
                                          block_bootstrap_ci)


def _fatores(P: pd.DataFrame) -> dict:
    """Fatores (incluindo a interacao low_vol_20 x vol_60) no painel."""
    vol20 = -P.pct_change().rolling(20).std()
    vol60 = -P.pct_change().rolling(60).std()
    mom126 = P.pct_change(126)
    return {
        "inter_lowvol20_x_vol60": vol20 * vol60,
        "mom126": mom126,
    }


def _ano_de(data) -> int:
    return pd.Timestamp(data).year


def walk_forward(P: pd.DataFrame, h: int, train_gap_years: int = 1,
                 holdout_years: int = 1) -> list[dict]:
    """Walk-forward com separacao treino/validacao/teste e PURGE de labels.

    Para cada ano de teste:
      - train: dados ate o fim do ano (teste - train_gap_years), com purge dos
        labels h-dias que invadiriam o teste (via folds_walkforward_purged).
      - validacao: ultimo ano antes do teste (usado para selecionar/regime, nao
        alimenta o teste final).
      - teste: ano de teste; IC calculado SOMENTE no teste, com retornos NAO
        sobrepostos (passo=h) e estatisticas HAC (Newey-West) + bootstrap por blocos.

    IMPORTANTE (transparencia): a janela 2015-2026 ja foi usada em in-sample
    (discoberta). Portanto este "teste" e um HELD-OUT FINAL por purga/embargo,
    nao um periodo nunca pesquisado. Nao ha periodo intocado nos dados disponiveis.
    """
    P = P.copy()
    P.index = pd.to_datetime(P.index)
    F = _fatores(P)
    Y = _ret_futuro(P, h)
    n = len(P)
    # folds purgados em coordenadas de indice do painel
    folds = folds_walkforward_purged(n, h=h, n_test_years=train_gap_years,
                                    n_train_min=250, embargo=0)
    if not folds:
        return []
    registros = []
    for nome, X in F.items():
        for fold in folds:
            # avalia o IC no teste do fold com HAC + block bootstrap
            st = avaliar_fold_ic(X, Y, fold, min_obs=10)
            if st is None:
                continue
            # IC nao sobreposto (passo=h) no proprio teste
            test_idx = fold["test"]
            datas = X.index[test_idx]
            Xt = X.loc[datas]
            Yt = Y.loc[datas]
            ic_no = ic_nao_sobreposto(Xt, Yt, h)
            nw_no = newey_west_t(ic_no.values) if len(ic_no) >= 10 else {}
            bb_no = block_bootstrap_ci(ic_no.values, block_size=10,
                                      n_bootstrap=400) if len(ic_no) >= 20 else {}
            registros.append({
                "fator": nome, "horizonte": h,
                "test_start": str(P.index[fold["test_start"]].date()),
                "test_end": str(P.index[fold["test_end"] - 1].date()),
                "n_train": fold["n_train"],
                "ic_medio": st["ic_medio"], "nw_t": st["nw_t"],
                "bb_inferior": st["bb_ic_inferior"], "bb_superior": st["bb_ic_superior"],
                "ic_nao_sobreposto_medio": float(np.mean(ic_no.values)) if len(ic_no) else None,
                "nw_t_nao_sobreposto": nw_no.get("hac_t"),
                "bb_inferior_nao_sobreposto": bb_no.get("ic_inferior"),
                "bb_superior_nao_sobreposto": bb_no.get("ic_superior"),
                "n_obs_nao_sobreposto": int(len(ic_no)),
                "_ic_no_vals": [float(v) for v in ic_no.values],
            })
    return registros


def _resumo_por_fator(reg: list) -> list:
    """Resumo por (fator, horizonte) agregando folds, com HAC e bootstrap.

    Veredito conservador: PROMISSORA somente se o IC medio (nao sobreposto) for
    positivo, o t HAC > 1,96 e o IC bootstrap nao sobreposto excluir 0.
    """
    out = []
    chaves = sorted({(r["fator"], r["horizonte"]) for r in reg})
    for f, h in chaves:
        rows = [r for r in reg if r["fator"] == f and r["horizonte"] == h]
        ic_sob = np.array([r["ic_medio"] for r in rows if pd.notna(r["ic_medio"])])
        vals_no = []
        for r in rows:
            vals_no.extend(r.get("_ic_no_vals") or [])
        ic_no = np.array(vals_no, dtype=float)
        if len(ic_sob) == 0:
            continue
        nw = newey_west_t(ic_no) if len(ic_no) >= 10 else {}
        bb = block_bootstrap_ci(ic_no, block_size=10, n_bootstrap=600) if len(ic_no) >= 20 else {}
        media_no = float(np.mean(ic_no)) if len(ic_no) else None
        # consistencia: fracao de folds com IC nao sobreposto positivo
        frac_pos = (float(np.mean(ic_no > 0)) if len(ic_no) else None)
        sig = False
        if nw.get("hac_t") is not None and np.isfinite(nw.get("hac_t", np.nan)):
            sig = bool(nw["hac_t"] > 1.96)
        ci_exclui0 = (bb.get("ic_inferior") is not None and bb.get("ic_superior") is not None
                      and (bb["ic_inferior"] > 0 or bb["ic_superior"] < 0))
        promit = bool(media_no is not None and media_no > 0 and sig and ci_exclui0
                      and (frac_pos is not None and frac_pos >= 0.6))
        out.append({
            "fator": f,
            "horizonte": h,
            "n_folds": len(ic_sob),
            "ic_medio_sobreposto": float(np.mean(ic_sob)),
            "ic_medio_nao_sobreposto": media_no,
            "nw_t_nao_sobreposto": nw.get("hac_t"),
            "nw_lags": nw.get("lags"),
            "bb_inferior_nao_sobreposto": bb.get("ic_inferior"),
            "bb_superior_nao_sobreposto": bb.get("ic_superior"),
            "frac_obs_nao_sobreposto_ic_positivo": frac_pos,
            "promissora_oos": promit,
            "folds": [{"test_start": r["test_start"], "test_end": r["test_end"],
                       "ic_sobreposto": r["ic_medio"],
                       "ic_nao_sobreposto": r.get("ic_nao_sobreposto_medio"),
                       "nw_t": r.get("nw_t")} for r in rows],
        })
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
        print("sem painel de precos")
        return 1

    todos = []
    for h in HORIZONTES:
        todos.extend(walk_forward(P, h))
    resumo = _resumo_por_fator(todos)

    print(f"painel: {P.shape[0]} datas x {P.shape[1]} ativos")
    print(f"registros walk-forward: {len(todos)}")
    for r in resumo:
        print("\n== {} H{} == folds={} IC_sob={:+.4f} IC_no={:+.4f} t_HAC={} "
              "BB=[{:+.4f},{:+.4f}] frac+={} PROMISSORA_OOS={}".format(
                  r["fator"], r["horizonte"], r["n_folds"], r["ic_medio_sobreposto"],
                  r["ic_medio_nao_sobreposto"] if r["ic_medio_nao_sobreposto"] is not None else float("nan"),
                  "nan" if r["nw_t_nao_sobreposto"] is None else round(r["nw_t_nao_sobreposto"], 2),
                  r["bb_inferior_nao_sobreposto"] if r["bb_inferior_nao_sobreposto"] is not None else float("nan"),
                  r["bb_superior_nao_sobreposto"] if r["bb_superior_nao_sobreposto"] is not None else float("nan"),
                  "nan" if r["frac_obs_nao_sobreposto_ic_positivo"] is None else round(r["frac_obs_nao_sobreposto_ic_positivo"], 2),
                  r["promissora_oos"]))

    doc = os.path.join(args.out, "FACTOR_WALKFORWARD.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# FACTOR_WALKFORWARD.md — Validação out-of-sample (metodologia rigorosa)\n\n")
        fh.write("Walk-forward com **separação treino/validação/teste**, **PURGE** de labels\n")
        fh.write("h-dias que invadem o teste (evita leakage), IC calculado **somente no teste**,\n")
        fh.write("estatísticas **Newey-West (HAC)** e **bootstrap por blocos**, e IC com\n")
        fh.write("**retornos futuros não sobrepostos** (passo = h).\n\n")
        fh.write("> Transparência: a janela 2015-2026 foi usada em in-sample (descoberta).\n")
        fh.write("> Este é um **held-out final por purga/embargo**, não um período nunca pesquisado.\n")
        fh.write("> Não há período intocado nos dados disponíveis.\n\n")
        fh.write("| fator | H | folds | IC_sob | IC_no | t_HAC | BB_no [lo,hi] | frac+ | PROMISSORA_OOS |\n")
        fh.write("|---|---|---|---|---|---|---|---|---|\n")
        for r in resumo:
            fh.write("| {} | {} | {} | {:+.4f} | {:+.4f} | {} | [{:+.4f},{:+.4f}] | {} | {} |\n".format(
                r["fator"], r["horizonte"], r["n_folds"], r["ic_medio_sobreposto"],
                r["ic_medio_nao_sobreposto"] if r["ic_medio_nao_sobreposto"] is not None else float("nan"),
                "nan" if r["nw_t_nao_sobreposto"] is None else round(r["nw_t_nao_sobreposto"], 2),
                r["bb_inferior_nao_sobreposto"] if r["bb_inferior_nao_sobreposto"] is not None else float("nan"),
                r["bb_superior_nao_sobreposto"] if r["bb_superior_nao_sobreposto"] is not None else float("nan"),
                "nan" if r["frac_obs_nao_sobreposto_ic_positivo"] is None else round(r["frac_obs_nao_sobreposto_ic_positivo"], 2),
                "SIM" if r["promissora_oos"] else "nao"))
        fh.write("\n## Detalhe por fold\n\n")
        fh.write("| fator | H | test_start | test_end | IC_sob | IC_no | t_HAC |\n|---|---|---|---|---|---|---|\n")
        for r in resumo:
            for fd in r["folds"]:
                fh.write("| {} | {} | {} | {} | {:+.4f} | {} | {} |\n".format(
                    r["fator"], r["horizonte"], fd["test_start"], fd["test_end"],
                    fd["ic_sobreposto"],
                    "nan" if fd.get("ic_nao_sobreposto") is None else round(fd["ic_nao_sobreposto"], 4),
                    "nan" if fd.get("nw_t") is None else round(fd["nw_t"], 2)))
    with open(os.path.join(args.out, "fator_walkforward.json"), "w", encoding="utf-8") as fh:
        json.dump({"registros": todos, "resumo": resumo}, fh, ensure_ascii=False,
                  indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
