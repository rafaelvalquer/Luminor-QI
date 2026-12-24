"""CAMP-CA-A — Auditoria/deteccao de anomalias e historico de eventos (P0/P6).

Lê COTAHIST (DuckDB, RAW), detecta saltos/anomalias (hipoteses, NAO ajusta),
estima fatores possíveis, e publica:
  - reports/data/HISTORICAL_ANOMALIES.md (hipoteses + evidencia + status)
  - reports/data/HISTORICAL_DATA_COVERAGE.md (cobertura por ativo/periodo)
  - reports/data/CORPORATE_ACTIONS_PENDING.md (hipoteses pendentes/quarentena)

NAO aplica ajustes: eventos exigem confirmacao documental (B3/CVM/companhias).
"""
from __future__ import annotations

import argparse
import os
import sys
import json

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.corporate_actions.anomaly_detection import detectar_anomalias, estimar_fator_evento

ATIVOS = ["ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3", "SAPR4",
          "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3", "KLBN4", "MDIA3",
          "ABEV3", "PSSA3", "BBSE3", "FLRY3"]


def _load_duckdb(ativos, ini, fim):
    import duckdb
    con = duckdb.connect()
    f = "data/curated/b3/cotahist/ano=*/*.parquet"
    filtro = ",".join(["?"] * len(ativos))
    q = f"""
    SELECT data_pregao, codneg, CAST(preult AS DOUBLE) AS preult, CAST(quatot AS DOUBLE) AS quatot,
           CAST(faccot AS DOUBLE) AS faccot, CAST(indopc AS DOUBLE) AS indopc
    FROM read_parquet(?)
    WHERE codneg IN ({filtro})
      AND CAST(substr(data_pregao,1,4) AS INT) BETWEEN ? AND ?
    ORDER BY codneg, data_pregao
    """
    df = con.execute(q, [f] + ativos + [ini, fim]).fetchdf()
    return df


def _serie_por_ativo(df):
    out = {}
    for a, g in df.groupby("codneg"):
        s = pd.Series(g["preult"].values, index=pd.to_datetime(g["data_pregao"])).sort_index()
        out[a] = s
    return pd.DataFrame(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/data")
    ap.add_argument("--ini", type=int, default=2000)
    ap.add_argument("--fim", type=int, default=2026)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    df = _load_duckdb(ATIVOS, args.ini, args.fim)
    if df.empty:
        print("sem dados COTAHIST")
        return 1
    precos = _serie_por_ativo(df)
    print(f"painel: {precos.shape[0]} datas x {precos.shape[1]} ativos")

    # detecta anomalias por ativo (preco bruto)
    todos = []
    for a, s in precos.items():
        det = detectar_anomalias(s.to_frame("A"), limiar_ret=0.35)
        if len(det):
            det["ativo"] = a
            todos.append(det)
    det = pd.concat(todos, ignore_index=True) if todos else pd.DataFrame()

    # cobertura por ativo
    cov = []
    for a, s in precos.items():
        cov.append({"ativo": a, "n_dias": int(s.notna().sum()),
                   "primeiro": str(s.first_valid_index().date()) if s.first_valid_index() is not None else None,
                   "ultimo": str(s.last_valid_index().date()) if s.last_valid_index() is not None else None})
    covdf = pd.DataFrame(cov)

    # escreve historico_anomalias
    linhas = ["# HISTORICAL_ANOMALIES.md — Anomalias detectadas (HIPOTESES, NAO ajustes)\n",
              "Fonte: COTAHIST B3 (RAW, precos brutos). Deteccao robusta (limiar 35%, MAD).",
              "`faccot`/`indopc` do COTAHIST foram 1/0 nos dias detectados (nao marcam evento),",
              "conforme limite conhecido: COTAHIST nao carrega eventos de forma confiavel.",
              "Todas as entradas sao PENDENTE_CONFIRMACAO; aplicacao somente apos documento oficial.\n",
              "| ativo | data | retorno | fator_estimado | z_mad | hipotese | status |",
              "|---|---|---|---|---|---|---|"]
    for _, r in det.sort_values("retorno").iterrows():
        linhas.append(f"| {r['ativo']} | {r['data']} | {r['retorno']:+.4f} | "
                  f"{r['fator_estimado']} | {r['z_mad']} | {r['hipotese']} | {r['status']} |")
    with open(os.path.join(args.out, "HISTORICAL_ANOMALIES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))

    # coverage
    cl = ["# HISTORICAL_DATA_COVERAGE.md — Cobertura por ativo\n",
          "| ativo | n_dias | primeiro | ultimo |", "|---|---|---|---|"]
    for _, r in covdf.sort_values("ativo").iterrows():
        cl.append(f"| {r['ativo']} | {r['n_dias']} | {r['primeiro']} | {r['ultimo']} |")
    cl.append("\nObservacao: cobertura nao implica ausencia de eventos; registros pendentes sao listados em CORPORATE_ACTIONS_PENDING.md.")
    with open(os.path.join(args.out, "HISTORICAL_DATA_COVERAGE.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(cl))

    # pending (hipoteses)
    pl = ["# CORPORATE_ACTIONS_PENDING.md — Hipoteses pendentes / quarentena\n",
          "Nada aqui esta confirmado. Aplicacao somente apos confirmacao documental.\n",
          "| ativo | data | retorno | fator_estimado | status |", "|---|---|---|---|---|"]
    for _, r in det.sort_values("retorno").iterrows():
        pl.append(f"| {r['ativo']} | {r['data']} | {r['retorno']:+.4f} | "
                f"{r['fator_estimado']} | {r['status']} |")
    with open(os.path.join(args.out, "CORPORATE_ACTIONS_PENDING.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(pl))

    # json
    with open(os.path.join(args.out, "historical_anomalies.json"), "w", encoding="utf-8") as f:
        json.dump({"n_anomalias": int(len(det)),
                "anomalias": det.to_dict("records") if len(det) else [],
                "cobertura": covdf.to_dict("records")},
                 f, ensure_ascii=False, indent=2, default=str)
    print(f"anomalias detectadas: {len(det)}")
    print(f"-> {args.out}/HISTORICAL_ANOMALIES.md, HISTORICAL_DATA_COVERAGE.md, CORPORATE_ACTIONS_PENDING.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
