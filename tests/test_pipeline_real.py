"""Testes de consulta e pipeline real (miniatura) sobre a base gerada.

Usam um ZIP COTAHIST de fixture pequena (rotulada como fixture de teste) para
validar o pipeline OBTER→IMPORTAR→PARQUET→DQ→CONSULTAR, sem dados reais.
A base real (2025) é processada separadamente e documentada em DATA_COLLECTION_STATUS.md.
"""

import zipfile
from pathlib import Path

import duckdb
import pytest

from core.market_data.data_quality import auditar_base
from core.market_data.historical_database import carregar_parquet
from integrations.market_data_providers.cotahist_file import coletar_cotahist

TAMANHO_REGISTRO = 245
_LARGURAS = {
    "tipreg": 2,
    "datpre": 8,
    "codbdi": 2,
    "codneg": 12,
    "tmperc": 3,
    "nomres": 12,
    "especi": 10,
    "prazot": 3,
    "modref": 4,
    "preabe": 13,
    "premax": 13,
    "premin": 13,
    "premed": 13,
    "preult": 13,
    "preofc": 13,
    "preofv": 13,
    "totneg": 5,
    "quatot": 18,
    "voltot": 18,
    "preex": 13,
    "indopc": 1,
    "datven": 8,
    "faccot": 7,
    "ptoexe": 13,
    "codisi": 12,
    "dismes": 3,
}
_NUMERICOS = {
    "tipreg",
    "datpre",
    "codbdi",
    "codneg",
    "totneg",
    "quatot",
    "voltot",
    "indopc",
    "datven",
    "faccot",
    "dismes",
}


def _registro(
    *,
    tipreg="01",
    datpre="20250120",
    codbdi="01",
    codneg="ITUB4",
    nomres="ITAUSA",
    especi="ON",
    preabe="1000000",
    premax="1050000",
    premin="980000",
    premed="1010000",
    preult="1020000",
    preofc="1015000",
    preofv="1015000",
    quatot="0000001000",
    voltot="1000000000000",
    totneg="00100",
    faccot="10000",
    codisi="BRITUB4S1192",
) -> str:
    campos = {
        "tipreg": tipreg,
        "datpre": datpre,
        "codbdi": codbdi,
        "codneg": codneg,
        "tmperc": "010",
        "nomres": nomres,
        "especi": especi,
        "prazot": "   ",
        "modref": "   ",
        "preabe": preabe,
        "premax": premax,
        "premin": premin,
        "premed": premed,
        "preult": preult,
        "preofc": preofc,
        "preofv": preofv,
        "totneg": totneg,
        "quatot": quatot,
        "voltot": voltot,
        "preex": "1000000",
        "indopc": "0",
        "datven": "        ",
        "faccot": faccot,
        "ptoexe": "             ",
        "codisi": codisi,
        "dismes": "000",
    }
    partes = []
    for chave, larg in _LARGURAS.items():
        v = campos[chave]
        partes.append(str(v).rjust(larg) if chave in _NUMERICOS else str(v).ljust(larg))
    return "".join(partes)[:245].ljust(245, " ")


def _trailer(total: int) -> str:
    return "99" + "COTAHIST.TEST" + "BOVESPA " + "20250120" + f"{total:011d}" + " " * 203


def _zip_fixture(tmp_path: Path, nome: str, linhas_det: list[str]) -> Path:
    conteudo = (
        _registro(tipreg="00")
        + "\n"
        + "\n".join(linhas_det)
        + "\n"
        + _trailer(len(linhas_det) + 2)
        + "\n"
    )
    p = tmp_path / nome
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("COTAHIST.TXT", conteudo)
    return p


def test_pipeline_real_minima_parquet_dq_consulta(tmp_path: Path):
    """Fixture pequena: coletar -> importar -> parquet -> DQ -> consulta DuckDB."""
    arq = _zip_fixture(
        tmp_path,
        "COTAHIST_A2025.ZIP",
        [_registro(codneg="ITUB4", preult="1020000"), _registro(codneg="PETR4", preult="3500000")],
    )
    out = tmp_path / "storage"
    res = coletar_cotahist(arq, out)
    assert res.estado in ("IMPORTADO", "VALIDADO")
    assert res.registros >= 2

    # Localiza o CSV normalizado e carrega em Parquet
    csvs = list(tmp_path.rglob("*.csv"))
    assert csvs, "esperava CSV normalizado"
    import pandas as pd

    df = pd.read_csv(csvs[0], dtype=str)
    registros = df.to_dict("records")
    carga = carregar_parquet(
        registros,
        tmp_path / "curated",
        fonte="b3",
        tipo_dado="cotahist",
        chave_deduplicacao="codneg",
        chave_data="data_pregao",
    )
    assert carga.registros_inseridos >= 2

    # Consulta DuckDB por ativo/período
    pq = str(tmp_path / "curated" / "b3" / "cotahist" / "ano=*" / "*.parquet")
    dfq = (
        duckdb.connect()
        .execute(f"SELECT codneg, data_pregao, preult, voltot FROM read_parquet('{pq}')")
        .fetchdf()
    )
    assert len(dfq) >= 2
    # Verifica um ticker conhecido
    tickers = set(dfq["codneg"].astype(str).str.strip())
    assert "ITUB4" in tickers or "PETR4" in tickers

    # DQ sobre os registros
    rel = auditar_base(registros, fonte="b3")
    assert rel.n_erros == 0  # fixtures válidas


def test_consulta_duckdb_por_periodo(tmp_path: Path):
    """Consulta por período/ativo via DuckDB sobre Parquet."""
    base = tmp_path / "curated"
    registros = [
        {"codneg": "A", "data_pregao": "2024-01-02", "preult": 10.0, "voltot": 1000.0},
        {"codneg": "A", "data_pregao": "2024-01-03", "preult": 11.0, "voltot": 1100.0},
        {"codneg": "B", "data_pregao": "2024-01-02", "preult": 20.0, "voltot": 2000.0},
    ]
    carregar_parquet(
        registros,
        base,
        fonte="b3",
        tipo_dado="cotahist",
        chave_deduplicacao="codneg",
        chave_data="data_pregao",
    )
    pq = str(base / "b3" / "cotahist" / "ano=*" / "*.parquet")
    df = (
        duckdb.connect()
        .execute(
            f"SELECT codneg, SUM(preult) AS soma FROM read_parquet('{pq}') "
            f"WHERE data_pregao BETWEEN '2024-01-01' AND '2024-01-31' GROUP BY codneg"
        )
        .fetchdf()
    )
    d = dict(zip(df["codneg"], df["soma"], strict=False))
    assert d["A"] == pytest.approx(21.0)
    assert d["B"] == pytest.approx(20.0)
