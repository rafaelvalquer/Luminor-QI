"""Download em lote de DFP/ITR da CVM para todos os anos disponíveis."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from integrations.fundamentals.cvm.download import baixar_cvm_ano
from integrations.fundamentals.cvm.importer import importar_cvm_ano


def main() -> None:
    parser = argparse.ArgumentParser(description="Download em lote DFP/ITR CVM")
    parser.add_argument("--tipo", default="DFP", choices=["DFP", "ITR"], help="Tipo de documento")
    parser.add_argument("--ano-inicio", type=int, default=2010, help="Ano inicial")
    parser.add_argument("--ano-fim", type=int, default=2025, help="Ano final")
    parser.add_argument("--pasta", default="data/raw/cvm", help="Pasta de saída")
    parser.add_argument("--não-importar", action="store_true", help="Apenas download, não importar")
    args = parser.parse_args()

    pasta = Path(args.pasta)
    pasta.mkdir(parents=True, exist_ok=True)

    for ano in range(args.ano_inicio, args.ano_fim + 1):
        print(f"\n=== {args.tipo} {ano} ===", flush=True)
        res = baixar_cvm_ano(ano, pasta, tipo=args.tipo)
        print(f"  Download: {res.status} - {res.tamanho} bytes", flush=True)
        if res.erro:
            print(f"  Erro: {res.erro}", flush=True)
        if res.status == "OK" and not args.não_importar and res.caminho:
            imp = importar_cvm_ano(ano, res.caminho, tipo=args.tipo)
            print(f"  Import: {imp['estado']} - {imp['n_empresas']} empresas, {imp['n_registros']} registros", flush=True)
            if imp["erros"]:
                print(f"  Erros: {imp['erros']}", flush=True)


if __name__ == "__main__":
    main()
