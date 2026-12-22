"""CLI de importação de dados (A3).

Uso:
    python -m integrations.data_ingestion.cli sintetico ITUB4 2024-01-01 2024-12-31 --out storage
    python -m integrations.data_ingestion.cli cotahist --arquivo COTAHIST.txt --out storage
    python -m integrations.data_ingestion.cli validar --manifesto storage/validated/..._manifesto.json
    python -m integrations.data_ingestion.cli status
    python -m integrations.data_ingestion.cli exportar --formato parquet --origem storage/normalized/...csv --destino storage/curated
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from integrations.data_ingestion.importer import importar_candles_sinteticos
from integrations.data_ingestion.pipeline import (
    executar_pipeline_cotahist,
    status_pipeline,
    validar_manifesto,
)
from integrations.market_data_providers.cotahist_file import coletar_cotahist


def _cmd_sintetico(args: argparse.Namespace) -> int:
    inicio = date.fromisoformat(args.inicio)
    fim = date.fromisoformat(args.fim)
    manifesto = importar_candles_sinteticos(args.ticker, inicio, fim, Path(args.out))
    print(f"Importados {manifesto.registros} registros (sintético). Manifesto: {manifesto.arquivo}")
    return 0


def _cmd_cotahist(args: argparse.Namespace) -> int:
    pipe = executar_pipeline_cotahist(Path(args.arquivo), Path(args.out))
    if pipe.erro:
        print(f"ERRO: {pipe.erro}")
        return 1
    for est in pipe.estagios:
        tag = " [ignorado: já processado]" if est.ignorado else ""
        print(
            f"  {est.estagio.value}: {est.arquivo} | registros={est.registros} | SHA={est.sha256[:12]}...{tag}"
        )
    final = pipe.estagio_final
    if final is not None:
        print(f"Pipeline concluído com sucesso. Estágio final: {final.value}")
    return 0


def _cmd_coletar(args: argparse.Namespace) -> int:
    """Coleta/importa um arquivo COTAHIST legítimo (ZIP/TXT) via coletor."""
    if args.fonte != "b3":
        print(f"FONTE_NAO_SUPORTADA: {args.fonte} (use 'b3' para COTAHIST)")
        return 2
    resultado = coletar_cotahist(
        Path(args.arquivo), Path(args.out), origem_licenca="B3 COTAHIST (arquivo local)"
    )
    print(
        json.dumps(
            {
                "arquivo": resultado.arquivo,
                "sha256": resultado.sha256,
                "encontrado": resultado.encontrado,
                "zip_inteiro": resultado.zip_inteiro,
                "registros": resultado.registros,
                "quarentena": resultado.quarantena
                if hasattr(resultado, "quarantena")
                else resultado.quarentena,
                "estado": resultado.estado,
                "observacoes": resultado.observacoes,
            },
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )
    return 0 if resultado.estado in ("IMPORTADO", "VALIDADO") else 1


def _cmd_importar_diretorio(args: argparse.Namespace) -> int:
    """Importa todos os arquivos COTAHIST (ZIP/TXT) de um diretório."""
    diretorio = Path(args.diretorio)
    if not diretorio.exists():
        print(f"Diretório não encontrado: {diretorio}")
        return 2
    arquivos = sorted(
        list(diretorio.glob("COTAHIST_*.zip")) + list(diretorio.glob("COTAHIST_*.txt"))
    )
    if not arquivos:
        print(f"Nenhum arquivo COTAHIST_*.zip/.txt em {diretorio}")
        return 1
    total = 0
    ok = 0
    for arq in arquivos:
        res = coletar_cotahist(arq, Path(args.out))
        total += 1
        if res.estado in ("IMPORTADO", "VALIDADO"):
            ok += 1
        print(f"{arq.name}: {res.estado} (registros={res.registros}, quarentena={res.quarentena})")
    print(f"Importados {ok}/{total} arquivos.")
    return 0 if ok == total else 1


def _cmd_validar_base(args: argparse.Namespace) -> int:
    """Audita a base (Parquet/CSV) com Data Quality e imprime o relatório."""
    from core.market_data.data_quality import auditar_base, relatorio_para_dict

    caminho = Path(args.caminho)
    if not caminho.exists():
        print(f"Caminho não encontrado: {caminho}")
        return 2
    # Lê CSV ou Parquet
    try:
        if caminho.suffix == ".parquet":
            import duckdb

            df = (
                duckdb.connect()
                .execute(f"SELECT * FROM read_parquet('{caminho.as_posix()}')")
                .fetchdf()
            )
        else:
            import pandas as pd  # type: ignore[import-untyped]

            df = pd.read_csv(caminho)
    except Exception as exc:  # noqa: BLE001
        print(f"ERRO ao ler base: {exc}")
        return 1
    registros = df.to_dict("records")
    rel = auditar_base(registros, fonte=args.fonte or "desconhecida")
    print(json.dumps(relatorio_para_dict(rel), ensure_ascii=False, indent=2, default=str))
    return 0 if rel.n_erros == 0 else 1


def _cmd_atualizar(args: argparse.Namespace) -> int:
    """Atualização incremental: reimporta arquivos novos/alterados no diretório."""
    diretorio = Path(args.diretorio)
    if not diretorio.exists():
        print(f"Diretório não encontrado: {diretorio}")
        return 2
    arquivos = sorted(
        list(diretorio.glob("COTAHIST_*.zip")) + list(diretorio.glob("COTAHIST_*.txt"))
    )
    print(f"Verificando {len(arquivos)} arquivo(s) para atualização incremental...")
    atualizados = 0
    for arq in arquivos:
        res = coletar_cotahist(arq, Path(args.out))
        if res.estado in ("IMPORTADO", "VALIDADO"):
            atualizados += 1
            print(f"UPDATED {arq.name}: {res.estado}")
        else:
            print(f"SKIP/BLOCKED {arq.name}: {res.estado}")
    print(f"Atualizações aplicadas: {atualizados}/{len(arquivos)}")
    return 0


def _cmd_status_dados(args: argparse.Namespace) -> int:
    """Status do banco histórico: lista manifestos/arquivos por fonte."""
    raiz = Path(args.out)
    manifestos = sorted(raiz.rglob("*manifesto*.json")) if raiz.exists() else []
    print(
        json.dumps(
            {"raiz": str(raiz), "manifestos": [str(m) for m in manifestos]},
            ensure_ascii=False,
            indent=2,
            default=str,
        )
    )
    return 0


def _cmd_validar(args: argparse.Namespace) -> int:
    resultado = validar_manifesto(Path(args.manifesto))
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if resultado["valido"] else 1


def _cmd_status(args: argparse.Namespace) -> int:
    status = status_pipeline(Path(args.out) if args.out else Path("storage"))
    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0


def _cmd_exportar(args: argparse.Namespace) -> int:
    origem = Path(args.origem)
    destino = Path(args.destino)
    destino.mkdir(parents=True, exist_ok=True)
    if args.formato == "parquet":
        import duckdb

        arquivo_saida = destino / (origem.stem + ".parquet")
        con = duckdb.connect()
        try:
            con.execute(
                f"COPY (SELECT * FROM read_csv_auto('{origem.as_posix()}')) "
                f"TO '{arquivo_saida.as_posix()}' (FORMAT PARQUET)"
            )
        finally:
            con.close()
        print(f"Exportado para Parquet: {arquivo_saida}")
    else:
        print(f"Formato não suportado: {args.formato}")
        return 1
    return 0


def main() -> int:  # noqa: C901
    parser = argparse.ArgumentParser(description="Luminor QI Data Ingestion CLI")
    sub = parser.add_subparsers(dest="comando", required=True)

    sint = sub.add_parser("sintetico", help="Importa dados sintéticos (testes)")
    sint.add_argument("ticker")
    sint.add_argument("inicio")
    sint.add_argument("fim")
    sint.add_argument("--out", default="storage")

    cotahist = sub.add_parser(
        "cotahist", help="Importa arquivo COTAHIST (TXT/ZIP) local via pipeline"
    )
    cotahist.add_argument("--arquivo", required=True, help="Caminho do arquivo COTAHIST")
    cotahist.add_argument("--out", default="storage", help="Pasta base do pipeline (storage)")

    validar = sub.add_parser("validar", help="Valida SHA-256 de um manifesto")
    validar.add_argument("--manifesto", required=True, help="Caminho do manifesto JSON")

    status_cmd = sub.add_parser("status", help="Mostra status dos estágios do pipeline")
    status_cmd.add_argument("--out", default="storage", help="Pasta base do pipeline")

    exportar = sub.add_parser("exportar", help="Exporta CSV normalizado para outro formato")
    exportar.add_argument("--formato", required=True, choices=["parquet"], help="Formato de saída")
    exportar.add_argument("--origem", required=True, help="Arquivo CSV de origem")
    exportar.add_argument("--destino", required=True, help="Pasta de destino")

    # ---- Comandos de coleta real e banco histórico ----
    coletar = sub.add_parser("coletar", help="Coleta/importa arquivo COTAHIST legítimo (fonte b3)")
    coletar.add_argument("--fonte", default="b3", choices=["b3"], help="Fonte (b3)")
    coletar.add_argument("--arquivo", required=True, help="Arquivo COTAHIST (ZIP/TXT) legítimo")
    coletar.add_argument("--out", default="storage", help="Pasta base de saída")

    import_dir = sub.add_parser("importar-diretorio", help="Importa COTAHIST_* de um diretório")
    import_dir.add_argument("--fonte", default="b3", help="Fonte (b3)")
    import_dir.add_argument("--diretorio", required=True, help="Diretório de entrada (data/raw/b3)")
    import_dir.add_argument("--out", default="storage", help="Pasta base de saída")

    validar_base = sub.add_parser("validar-base", help="Audita a base (Data Quality)")
    validar_base.add_argument("--caminho", required=True, help="Arquivo (CSV/Parquet) a auditar")
    validar_base.add_argument("--fonte", default=None, help="Fonte para o relatório")

    atualizar = sub.add_parser("atualizar", help="Atualização incremental de arquivos locais")
    atualizar.add_argument("--fonte", default="b3", help="Fonte (b3)")
    atualizar.add_argument("--diretorio", required=True, help="Diretório de entrada")
    atualizar.add_argument("--out", default="storage", help="Pasta base de saída")

    status_dados = sub.add_parser("status-base", help="Status do banco histórico/manifestos")
    status_dados.add_argument("--out", default="storage", help="Pasta base")

    args = parser.parse_args()
    if args.comando == "sintetico":
        return _cmd_sintetico(args)
    if args.comando == "cotahist":
        return _cmd_cotahist(args)
    if args.comando == "validar":
        return _cmd_validar(args)
    if args.comando == "status":
        return _cmd_status(args)
    if args.comando == "exportar":
        return _cmd_exportar(args)
    if args.comando == "coletar":
        return _cmd_coletar(args)
    if args.comando == "importar-diretorio":
        return _cmd_importar_diretorio(args)
    if args.comando == "validar-base":
        return _cmd_validar_base(args)
    if args.comando == "atualizar":
        return _cmd_atualizar(args)
    if args.comando == "status-base":
        return _cmd_status_dados(args)
    if args.comando == "status":
        return _cmd_status(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
