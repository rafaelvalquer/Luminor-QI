"""População em lote dos anos COTAHIST (Etapa B 2015-2026, Etapa C 2000-2014).

Para cada ano: tenta baixar (cache/integrity), importa via coletor, carrega em
Parquet e audita com Data Quality. Registra resultado por ano no relatório
(DATA_COLLECTION_STATUS). Não interrompe se um ano falhar/BLOQUEADO.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from core.market_data.data_quality import auditar_base
from core.market_data.historical_database import carregar_parquet
from integrations.market_data_providers.cotahist_download import baixar_cotahist_ano
from integrations.market_data_providers.cotahist_file import coletar_cotahist

RAW = Path("data/raw/b3")
CURATED = Path("data/curated")


def processar_ano(ano: int) -> dict[str, Any]:
    t0 = time.time()
    row: dict[str, Any] = {"ano": ano}
    try:
        dl = baixar_cotahist_ano(ano, RAW)
        row["download_status"] = dl.status
        row["sha256"] = dl.sha256
        row["tamanho_compactado"] = dl.tamanho
        if dl.status not in ("OK", "JA_EXISTE") or dl.caminho is None:
            row["import_status"] = "BLOQUEADO"
            row["erro"] = dl.erro
            row["tempo_s"] = round(time.time() - t0, 2)
            return row
        # Importa (coletor)
        res = coletar_cotahist(dl.caminho, Path("storage"))
        row["import_status"] = res.estado
        row["registros_parseados"] = res.registros
        row["quarentena"] = res.quarentena
        if res.estado in ("IMPORTADO", "VALIDADO") and res.manifesto:
            # Carrega o CSV normalizado em Parquet
            csv_path = Path(res.manifesto)
            if csv_path.exists():
                import pandas as pd  # type: ignore[import-untyped]

                df = pd.read_csv(csv_path, dtype=str)
                carga = carregar_parquet(
                    df.to_dict("records"),
                    CURATED,
                    fonte="b3",
                    tipo_dado="cotahist",
                    chave_deduplicacao="codneg",
                    chave_data="data_pregao",
                )
                row["parquet_inseridos"] = carga.registros_inseridos
                row["duplicados"] = carga.duplicados_ignorados
                # Data Quality sobre o parquet do ano (se existir)
                pq = str(CURATED / "b3" / "cotahist" / f"ano={ano}" / "*.parquet")
                try:
                    import duckdb

                    dfq = duckdb.connect().execute(f"SELECT * FROM read_parquet('{pq}')").fetchdf()
                    rel = auditar_base(dfq.to_dict("records"), fonte="b3")
                    row["dq_ativos"] = rel.n_ativos
                    row["dq_erros"] = rel.n_erros
                    row["dq_quarentena"] = rel.em_quarentena
                except Exception as exc:  # noqa: BLE001
                    row["dq_erros"] = -1
                    row["dq_erro"] = str(exc)
        row["tempo_s"] = round(time.time() - t0, 2)
    except Exception as exc:  # noqa: BLE001
        row["import_status"] = "ERRO"
        row["erro"] = str(exc)
        row["tempo_s"] = round(time.time() - t0, 2)
    return row


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--inicio", type=int, default=2015)
    parser.add_argument("--fim", type=int, default=2026)
    args = parser.parse_args()
    anos = list(range(args.inicio, args.fim + 1))
    resultado = []
    for ano in anos:
        row = processar_ano(ano)
        row["etapa"] = "lote"
        resultado.append(row)
        print(json.dumps(row, ensure_ascii=False, default=str), flush=True)
    out = Path("data/reports/populacao_cotahist.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    exist = {}
    if out.exists():
        try:
            for r in json.loads(out.read_text(encoding="utf-8")):
                exist[r["ano"]] = r
        except Exception:
            exist = {}
    for row in resultado:
        exist[row["ano"]] = row  # upsert por ano
    out.write_text(
        json.dumps([exist[a] for a in sorted(exist)], ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )
    print(f"\nConsolidado: {len(exist)} anos -> {out}")


if __name__ == "__main__":
    main()
