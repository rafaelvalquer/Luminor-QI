"""Testes do Pipeline de Ingestão (RAW → VALIDATED → NORMALIZED → CURATED)."""

from datetime import date
from pathlib import Path

from integrations.data_ingestion.pipeline import (
    EstagioPipeline,
    executar_pipeline_cotahist,
    executar_pipeline_sintetico,
    status_pipeline,
    validar_manifesto,
)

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
    datpre="20240102",
    codbdi="01",
    codneg="000000",
    tmperc="VIS",
    nomres="ITAUNB CONS",
    especi="ITUB4",
    prazot="   ",
    modref="   ",
    preabe="1000000",
    premax="1050000",
    premin="980000",
    premed="1010000",
    preult="1000000",
    preofc="1005000",
    preofv="1005000",
    totneg="00100",
    quatot="0000001000",
    voltot="1000000000000",
    preex="1000000",
    indopc="0",
    datven="        ",
    faccot="10000",
    ptoexe="             ",
    codisi="BRITUB4S1192",
    dismes="000",
) -> str:
    """Constrói uma linha de 245 bytes com offsets oficiais."""
    campos = {
        "tipreg": tipreg,
        "datpre": datpre,
        "codbdi": codbdi,
        "codneg": codneg,
        "tmperc": tmperc,
        "nomres": nomres,
        "especi": especi,
        "prazot": prazot,
        "modref": modref,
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
        "preex": preex,
        "indopc": indopc,
        "datven": datven,
        "faccot": faccot,
        "ptoexe": ptoexe,
        "codisi": codisi,
        "dismes": dismes,
    }
    partes = []
    for chave, larg in _LARGURAS.items():
        valor = campos[chave]
        if chave in _NUMERICOS:
            partes.append(str(valor).rjust(larg))
        else:
            partes.append(str(valor).ljust(larg))
    linha = "".join(partes)
    return linha[:245].ljust(245, " ")


def _header() -> str:
    return _registro(tipreg="00")


def _trailer(total: int) -> str:
    return _registro(
        tipreg="99",
        totneg=f"{total:05d}",
        quatot=" " * 18,
        voltot=" " * 18,
        datven="        ",
        faccot="10000",
        codisi=" " * 12,
        dismes="000",
        ptoexe=" " * 13,
    )


def _arquivo_cotahist_tmp(tmp_path: Path, n_registros: int = 2) -> Path:
    """Cria um arquivo COTAHIST TXT válido em tmp_path."""
    linhas = [_header()]
    for i in range(n_registros):
        linhas.append(_registro(datpre=f"2024010{i + 2}"))
    linhas.append(_trailer(n_registros))
    arquivo = tmp_path / "COTAHIST_TEST.txt"
    arquivo.write_text("\n".join(linhas) + "\n", encoding="latin-1")
    return arquivo


def test_pipeline_sintetico_fluxo_completo(tmp_path: Path):
    """Pipeline sintético: RAW → NORMALIZED → CURATED (Parquet)."""
    pipe = executar_pipeline_sintetico(
        "ITUB4", date(2024, 1, 2), date(2024, 1, 10), pasta_base=tmp_path
    )
    assert pipe.sucesso
    assert pipe.erro is None
    assert pipe.tipo == "sintetico"
    estagios = [e.estagio for e in pipe.estagios]
    assert EstagioPipeline.RAW in estagios
    assert EstagioPipeline.NORMALIZED in estagios
    assert EstagioPipeline.CURATED in estagios
    # Parquet gerado
    pasta_curated = tmp_path / EstagioPipeline.CURATED.value
    parquets = list(pasta_curated.glob("*.parquet"))
    assert len(parquets) >= 1


def test_pipeline_sintetico_deduplicacao(tmp_path: Path):
    """Segundo pipeline com mesma entrada ignora estágios já processados."""
    pipe1 = executar_pipeline_sintetico(
        "PETR4", date(2024, 1, 2), date(2024, 1, 5), pasta_base=tmp_path
    )
    assert pipe1.sucesso
    pipe2 = executar_pipeline_sintetico(
        "PETR4", date(2024, 1, 2), date(2024, 1, 5), pasta_base=tmp_path
    )
    assert pipe2.sucesso
    # Todos os estágios devem ser ignorados (desduplicados por SHA-256)
    for est in pipe2.estagios:
        assert est.ignorado is True


def test_pipeline_cotahist_fluxo_completo(tmp_path: Path):
    """Pipeline COTAHIST: RAW → VALIDATED → NORMALIZED → CURATED."""
    arquivo = _arquivo_cotahist_tmp(tmp_path, n_registros=2)
    pipe = executar_pipeline_cotahist(arquivo, pasta_base=tmp_path)
    assert pipe.sucesso
    assert pipe.erro is None
    assert pipe.tipo == "cotahist"
    estagios = [e.estagio for e in pipe.estagios]
    assert EstagioPipeline.RAW in estagios
    assert EstagioPipeline.VALIDATED in estagios
    assert EstagioPipeline.NORMALIZED in estagios
    assert EstagioPipeline.CURATED in estagios
    # Registros válidos preservados
    est_valid = next(e for e in pipe.estagios if e.estagio == EstagioPipeline.VALIDATED)
    assert est_valid.registros == 2
    # Parquet gerado
    pasta_curated = tmp_path / EstagioPipeline.CURATED.value
    parquets = list(pasta_curated.glob("*.parquet"))
    assert len(parquets) >= 1


def test_pipeline_cotahist_ohlc_quarentena(tmp_path: Path):
    """Registro com OHLC inválido vai para quarentena, não para registros."""
    linha_valida = _registro(datpre="20240102")
    linha_invalida = _registro(
        datpre="20240103", premax="900000", premin="950000"
    )  # PREMAX < PREMIN
    conteudo = _header() + "\n" + linha_valida + "\n" + linha_invalida + "\n" + _trailer(2)
    arquivo = tmp_path / "COTAHIST_QUAR.txt"
    arquivo.write_text(conteudo, encoding="latin-1")
    pipe = executar_pipeline_cotahist(arquivo, pasta_base=tmp_path)
    assert pipe.sucesso
    est_valid = next(e for e in pipe.estagios if e.estagio == EstagioPipeline.VALIDATED)
    assert est_valid.registros == 1  # apenas o válido


def test_status_pipeline_retorna_estagios(tmp_path: Path):
    """Status lista todos os estágios mesmo vazios."""
    status = status_pipeline(tmp_path)
    for estagio in EstagioPipeline:
        assert estagio.value in status
        assert "pasta" in status[estagio.value]
        assert "manifestos" in status[estagio.value]


def test_validar_manifesto_correto(tmp_path: Path):
    """Validação de manifesto com SHA-256 correspondente retorna válido."""
    pipe = executar_pipeline_sintetico(
        "VALE3", date(2024, 1, 2), date(2024, 1, 4), pasta_base=tmp_path
    )
    assert pipe.sucesso
    manifesto_path = next(
        mpath
        for est in pipe.estagios
        if est.manifesto is not None
        for mpath in (tmp_path / est.estagio.value).glob("*_manifesto.json")
    )
    resultado = validar_manifesto(manifesto_path)
    assert resultado["valido"] is True
    assert resultado["arquivo_existe"] is True


def test_validar_manifesto_arquivo_inexistente(tmp_path: Path):
    """Validação de manifesto cujo arquivo foi removido retorna inválido."""
    manifesto_path = tmp_path / "manifest" / "x_manifesto.json"
    manifesto_path.parent.mkdir(parents=True, exist_ok=True)
    manifesto_path.write_text(
        '{"fonte":"test","ativo":"X","periodo_inicio":"2024-01-01","periodo_fim":"2024-01-02","arquivo":"nao_existe.csv","sha256":"abc","registros":0,"status":"pendente"}',
        encoding="utf-8",
    )
    resultado = validar_manifesto(manifesto_path)
    assert resultado["valido"] is False
    assert resultado["arquivo_existe"] is False


def test_parquet_legivel_via_duckdb(tmp_path: Path):
    """O Parquet gerado pode ser lido de volta via DuckDB."""
    import duckdb

    pipe = executar_pipeline_sintetico(
        "BBDC4", date(2024, 1, 2), date(2024, 1, 5), pasta_base=tmp_path
    )
    assert pipe.sucesso
    pasta_curated = tmp_path / EstagioPipeline.CURATED.value
    parquet = next(pasta_curated.glob("*.parquet"))
    con = duckdb.connect()
    try:
        df = con.execute(
            f"SELECT COUNT(*) AS n FROM read_parquet('{parquet.as_posix()}')"
        ).fetchone()
    finally:
        con.close()
    assert df[0] > 0
