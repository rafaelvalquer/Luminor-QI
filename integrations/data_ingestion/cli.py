"""CLI de importação de dados (A3).

Uso:
    python -m integrations.data_ingestion.cli sintetico ITUB4 2024-01-01 2024-12-31 --out data/imports

A importação sintética NÃO usa dados reais. Serva para validar manifests/checksums.
"""

from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

from integrations.data_ingestion.cotahist import importar_cotahist
from integrations.data_ingestion.importer import importar_candles_sinteticos


def main() -> None:
    parser = argparse.ArgumentParser(description="Luminor QI Data Ingestion CLI")
    sub = parser.add_subparsers(dest="comando", required=True)

    sint = sub.add_parser("sintetico", help="Importa dados sintéticos (testes)")
    sint.add_argument("ticker")
    sint.add_argument("inicio")
    sint.add_argument("fim")
    sint.add_argument("--out", default="data/imports")

    cotahist = sub.add_parser("cotahist", help="Importa arquivo COTAHIST (TXT/ZIP) local")
    cotahist.add_argument("--arquivo", required=True, help="Caminho do arquivo COTAHIST")
    cotahist.add_argument("--out", default="data/imports", help="Pasta de saída")

    args = parser.parse_args()
    if args.comando == "sintetico":
        inicio = date.fromisoformat(args.inicio)
        fim = date.fromisoformat(args.fim)
        manifesto = importar_candles_sinteticos(args.ticker, inicio, fim, Path(args.out))
        print(
            f"Importados {manifesto.registros} registros (sintético). Manifesto: {manifesto.arquivo}"
        )
    elif args.comando == "cotahist":
        manifesto = importar_cotahist(Path(args.arquivo), Path(args.out))
        print(
            f"Importados {manifesto.registros} registros (COTAHIST). Manifesto: {manifesto.arquivo}"
        )


if __name__ == "__main__":
    main()
