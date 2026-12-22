"""Testes da coleta real / banco histórico / Data Quality (sem dados sintéticos na base real).

NOTA: os fixtures aqui são ROTULADAS como fixtures de teste (construídas a partir
do layout oficial 245 bytes) e servem para validar a MECÂNICA de coleta/importação/
quarentena/DQ. A base histórica REAL nunca é populada com dados sintéticos.
"""

import zipfile
from datetime import date
from pathlib import Path

import pytest

from core.market_data.data_quality import auditar_base, relatorio_para_dict
from core.market_data.historical_database import (
    carregar_parquet,
    criar_schema_postgres,
    sha256_arquivo,
)
from integrations.market_data_providers.cotahist_file import coletar_cotahist
from integrations.market_data_providers.cotahist_file import sha256_arquivo as sha256_coletor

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
        partes.append(str(valor).rjust(larg) if chave in _NUMERICOS else str(valor).ljust(larg))
    return "".join(partes)[:245].ljust(245, " ")


def _header() -> str:
    return _registro(tipreg="00")


def _trailer_oficial(total: int) -> str:
    total_str = f"{total:011d}"
    linha = "99" + "COTAHIST.2024" + "BOVESPA " + "20240101" + total_str + " " * 203
    assert len(linha) == 245
    return linha


def _conteudo_cotahist(n: int = 2) -> str:
    linhas = [_header()]
    for i in range(n):
        linhas.append(_registro(datpre=f"2024010{i + 2}"))
    linhas.append(_trailer_oficial(n + 2))  # inclui header+trailer
    return "\n".join(linhas) + "\n"


def _escrever_zip(tmp_path: Path, nome: str, conteudo: str) -> Path:
    caminho = tmp_path / nome
    with zipfile.ZipFile(caminho, "w") as z:
        z.writestr("COTAHIST.TXT", conteudo)
    return caminho


def test_sha256_arquivo_consistente(tmp_path: Path):
    f = tmp_path / "x.bin"
    f.write_bytes(b"abc")
    assert sha256_arquivo(f) == sha256_coletor(f)
    assert len(sha256_arquivo(f)) == 64


def test_coletar_cotahist_zip_valido_importa(tmp_path: Path):
    """Coletor processa ZIP válido e importa (fixture de teste)."""
    arq = _escrever_zip(tmp_path, "COTAHIST_A2024.ZIP", _conteudo_cotahist(2))
    out = tmp_path / "storage"
    res = coletar_cotahist(arq, out)
    assert res.encontrado is True
    assert res.zip_inteiro is True
    assert res.registros >= 1
    assert res.estado in ("IMPORTADO", "VALIDADO")
    # Manifesto/arquivo gerado pelo importador (persistência efetiva)
    assert res.manifesto is not None or res.estado == "IMPORTADO"
    saida = Path(res.manifesto) if res.manifesto else None
    assert saida is None or saida.exists()


def test_coletar_cotahist_sem_arquivo_bloqueado(tmp_path: Path):
    """Sem arquivo → BLOQUEADO, sem emular dados."""
    res = coletar_cotahist(tmp_path / "NAO_EXISTE.ZIP", tmp_path / "out")
    assert res.encontrado is False
    assert res.estado == "BLOQUEADO"
    assert any("não encontrado" in o.lower() for o in res.observacoes)


def test_coletar_cotahist_zip_corrompido_bloqueado(tmp_path: Path):
    """ZIP corrompido (CRC inválido) → BLOQUEADO."""
    arq = tmp_path / "COTAHIST_CORROMPIDO.ZIP"
    arq.write_bytes(b"PK\x03\x04invalido!!!!")
    res = coletar_cotahist(arq, tmp_path / "out")
    assert res.estado == "BLOQUEADO"
    assert res.zip_inteiro is False


def test_cotahist_txt_direto(tmp_path: Path):
    """TXT direto (não ZIP) também é processado."""
    arq = tmp_path / "COTAHIST_A2024.TXT"
    arq.write_text(_conteudo_cotahist(2), encoding="latin-1")
    res = coletar_cotahist(arq, tmp_path / "out")
    assert res.encontrado is True
    assert res.registros >= 1
    assert res.estado in ("IMPORTADO", "VALIDADO")


def test_carregar_parquet_particiona_e_deduplica(tmp_path: Path):
    """Carga Parquet particiona por ano e deduplica por (ticker, data)."""
    base = tmp_path / "curated"
    registros = [
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
            "volume_financeiro": 1050,
        },
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
            "volume_financeiro": 1050,
        },  # duplicata
        {
            "ticker": "B",
            "data": "2024-01-03",
            "abertura": 20,
            "maxima": 21,
            "minima": 19,
            "fechamento": 20.5,
            "volume": 50,
            "volume_financeiro": 1025,
        },
    ]
    res = carregar_parquet(
        registros,
        base,
        fonte="b3",
        tipo_dado="candles",
        chave_deduplicacao="ticker",
        chave_data="data",
    )
    assert res.registros_inseridos == 2  # 1 duplicata ignorada
    assert res.duplicados_ignorados == 1
    assert res.estado == "IMPORTADO"
    assert res.arquivo_parquet is not None
    # Existe parquet particionado por ano
    assert any((tmp_path / "curated" / "b3" / "candles").rglob("*.parquet"))


def test_carregar_parquet_quarentena_candle_invalido(tmp_path: Path):
    """Candle com preço negativo/inconsistente → quarentena (não inserido)."""
    base = tmp_path / "curated"
    registros = [
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": -1,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
            "volume_financeiro": -100,
        },  # inválido
        {
            "ticker": "B",
            "data": "2024-01-03",
            "abertura": 20,
            "maxima": 21,
            "minima": 19,
            "fechamento": 20.5,
            "volume": 50,
            "volume_financeiro": 1025,
        },
    ]
    res = carregar_parquet(
        registros,
        base,
        fonte="b3",
        tipo_dado="candles",
        chave_deduplicacao="ticker",
        chave_data="data",
    )
    assert res.em_quarentena >= 1
    assert res.registros_inseridos == 1


def test_candle_cru_escala_faccot_lote(tmp_path: Path):
    """Registro cru: preços brutos /100 (2 casas implícitas); FATCO é lote, não escala."""
    from core.market_data.instrumentos import tipo_instrumento, to_candle

    reg = {
        "codbdi": "12", "codneg": "ITIP11", "especi": "CI",
        "data_pregao": "2025-01-02",
        "preabe": "0000000006900", "premax": "0000000006924",
        "premim": "0000000006808", "preult": "0000000006839",
        "quatot": "1125", "voltot": "00000007684751", "totneg": "59",
        "faccot": "1",
    }
    c = to_candle(reg)
    assert c is not None
    assert c["abertura"] == pytest.approx(69.00)
    assert c["maxima"] == pytest.approx(69.24)
    assert c["minima"] == pytest.approx(68.08)
    assert c["fechamento"] == pytest.approx(68.39)
    assert c["volume"] == 1125
    assert c["volume_financeiro"] == pytest.approx(76847.51)
    assert c["numero_negocios"] == 59
    assert c["lote"] == 1  # FATCO = lote, não fator de escala
    assert c["mercado"] == "AVISTA"
    assert tipo_instrumento("12", "CI") == "ETF"


def test_candle_precos_reais_sem_escala(tmp_path: Path):
    """Base curada já em R$: não divide por 100; usa OHLC real."""
    from core.market_data.instrumentos import candle_de_precos_reais

    reg = {
        "codbdi": "78", "codneg": "ITSA3", "especi": "ON",
        "data_pregao": "2025-01-02",
        "preabe": "9.20", "premax": "9.34", "premim": "9.14", "preult": "9.31",
        "quatot": "98000", "voltot": "907978", "totneg": "372",
    }
    c = candle_de_precos_reais(reg)
    assert c is not None
    assert c["abertura"] == pytest.approx(9.20)
    assert c["maxima"] == pytest.approx(9.34)
    assert c["minima"] == pytest.approx(9.14)
    assert c["fechamento"] == pytest.approx(9.31)
    assert c["volume"] == 98000
    assert c["tipo"] == "ACAO"
    assert c["mercado"] == "AVISTA"


def test_deduplicacao_preserva_mercado_diferente():
    """Mesmo ticker/data em codbdi diferente NÃO é duplicado; mesma chave é."""
    from core.market_data.data_quality import auditar_base

    def row(codbdi, especi):
        return {"codbdi": codbdi, "codneg": "X", "especi": especi,
                "data_pregao": "2025-01-02", "preabe": "10", "premax": "11",
                "premim": "9", "preult": "10.5", "quatot": "100",
                "voltot": "1000", "totneg": "1"}

    base = [row("78", "ON"), row("34", "DRN"), row("78", "ON")]  # 3ª é duplicata da 1ª
    rel = auditar_base(base)
    d = relatorio_para_dict(rel)
    assert d["n_erros"] == 1  # só a duplicata exata
    assert [a["codigo"] for a in d["achados"]].count("DUPLICIDADE") == 1


def test_data_futura_referencia():
    """DATA_FUTURA respeita data_referencia."""
    from datetime import date

    from core.market_data.data_quality import auditar_base

    regs = [{"codbdi": "78", "codneg": "X", "especi": "ON", "data_pregao": "2026-12-30",
             "preabe": "10", "premax": "11", "premim": "9", "preult": "10.5",
             "quatot": "100", "voltot": "1000", "totneg": "1"}]
    rel1 = auditar_base(regs)
    d1 = relatorio_para_dict(rel1)
    assert "DATA_FUTURA" in {a["codigo"] for a in d1["achados"]}
    rel2 = auditar_base(regs, data_referencia=date(2027, 1, 1))
    d2 = relatorio_para_dict(rel2)
    assert "DATA_FUTURA" not in {a["codigo"] for a in d2["achados"]}


def test_atualizar_ano_preserva_outros_anos(tmp_path: Path):
    """atualizar_ano substitui só o ano informado, preservando os demais."""
    import duckdb

    from core.market_data.historical_database import atualizar_ano, carregar_parquet

    base = tmp_path / "curated"
    regs_2024 = [
        {"ticker": "A", "data": "2024-01-02", "abertura": 10.0, "maxima": 11.0,
         "minima": 9.0, "fechamento": 10.5, "volume": 100, "volume_financeiro": 1000.0},
    ]
    regs_2025 = [
        {"ticker": "A", "data": "2025-01-02", "abertura": 20.0, "maxima": 21.0,
         "minima": 19.0, "fechamento": 20.5, "volume": 200, "volume_financeiro": 4000.0},
    ]
    carregar_parquet(regs_2024, base, fonte="b3", tipo_dado="candles",
                     chave_deduplicacao="ticker", chave_data="data")
    carregar_parquet(regs_2025, base, fonte="b3", tipo_dado="candles",
                     chave_deduplicacao="ticker", chave_data="data")

    regs_2024_novos = regs_2024 + [
        {"ticker": "B", "data": "2024-01-03", "abertura": 30.0, "maxima": 31.0,
         "minima": 29.0, "fechamento": 30.5, "volume": 300, "volume_financeiro": 9000.0},
    ]
    atualizar_ano(regs_2024_novos, base, fonte="b3", tipo_dado="candles", ano=2024)

    pq_real = str(base / "b3" / "candles" / "ano=*" / "*.parquet")
    df = duckdb.connect().execute(
        f"SELECT data, ticker FROM read_parquet('{pq_real}') ORDER BY data"
    ).fetchdf()
    assert "2024-01-03" in set(df["data"])
    assert "2025-01-02" in set(df["data"])
    assert (df["data"] == "2024-01-02").sum() == 1  # sem duplicata do 2024 antigo


def test_tipo_instrumento_especi_sufixada():
    """`especi` com sufixos ("PN  EJ  N1") classifica como ACAO."""
    from core.market_data.instrumentos import tipo_instrumento

    assert tipo_instrumento("02", "PN  EJ  N1") == "ACAO"
    assert tipo_instrumento("78", "ON") == "ACAO"
    assert tipo_instrumento("12", "CI") == "ETF"
    assert tipo_instrumento("34", "DRN") == "BDR"
    assert tipo_instrumento("207", "ON") == "DERIVATIVO"


def test_filtro_avista_no_experimento():
    """O filtro de mercado à vista aceita codbdi normalizado a 3 dígitos."""
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "scripts" / "experimento_real.py"
    spec = importlib.util.spec_from_file_location("exp_real", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert "002" in mod._MERCADOS_AVISTA
    assert "078" in mod._MERCADOS_AVISTA
    assert "207" not in mod._MERCADOS_AVISTA


def test_auditar_base_duplicidade_e_preco_negativo():
    regs = [
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
        },
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
        },  # duplicata
        {
            "ticker": "B",
            "data": "2024-01-03",
            "abertura": -5,
            "maxima": 21,
            "minima": 19,
            "fechamento": 20.5,
            "volume": 50,
        },  # preço negativo
    ]
    rel = auditar_base(regs, fonte="b3")
    d = relatorio_para_dict(rel)
    assert d["n_registros"] == 3
    assert d["n_erros"] >= 2  # duplicidade + preço negativo
    codigos = {a["codigo"] for a in d["achados"]}
    assert "DUPLICIDADE" in codigos
    assert "PRECO_NEGATIVO_ZERO" in codigos


def test_auditar_base_detecta_sintetico_misturado():
    regs = [
        {
            "ticker": "A",
            "data": "2024-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
            "eh_sintetico": True,
        },
        {
            "ticker": "B",
            "data": "2024-01-03",
            "abertura": 20,
            "maxima": 21,
            "minima": 19,
            "fechamento": 20.5,
            "volume": 50,
            "origem": "b3",
        },
    ]
    rel = auditar_base(regs, fonte="mista")
    assert rel.sinteticos_misturados == 1
    d = relatorio_para_dict(rel)
    assert "SINTETICO_MISTURADO" in {a["codigo"] for a in d["achados"]}


def test_auditar_base_fora_calendario_e_futura():
    regs = [
        {
            "ticker": "A",
            "data": "2030-01-02",
            "abertura": 10,
            "maxima": 11,
            "minima": 9,
            "fechamento": 10.5,
            "volume": 100,
        },  # futuro
        {
            "ticker": "B",
            "data": "2024-01-02",
            "abertura": 20,
            "maxima": 21,
            "minima": 19,
            "fechamento": 20.5,
            "volume": 50,
        },
    ]
    calendario = {date(2024, 1, 2), date(2024, 1, 3)}
    rel = auditar_base(regs, fonte="b3", janera_calendario=calendario)
    codigos = {a.codigo for a in rel.achados}
    assert "DATA_FUTURA" in codigos
    assert "FORA_CALENDARIO" in codigos


def test_zip_membro_sem_extensao_e_processado(tmp_path: Path):
    """ZIP com membro sem extensão (ex.: COTAHIST.A2000) é processado."""
    from integrations.market_data_providers.cotahist_file import _zip_inteiro

    conteudo = _header() + "\n" + _registro() + "\n" + _trailer_oficial(3) + "\n"
    p = tmp_path / "COTAHIST_A2000.ZIP"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("COTAHIST.A2000", conteudo)  # membro SEM extensao
    ok, membros = _zip_inteiro(p)
    assert ok is True
    assert len(membros) == 1
    # E o coletor consegue importar
    res = coletar_cotahist(p, tmp_path / "out")
    assert res.estado in ("IMPORTADO", "VALIDADO")
    assert res.registros >= 1


def test_carregar_parquet_idempotente_por_ano(tmp_path: Path):
    """carregar_parquet é aditivo e não duplica chaves; atualizar_ano substitui o ano."""
    from core.market_data.historical_database import atualizar_ano, carregar_parquet

    base = tmp_path / "curated"
    regs = [
        {"codneg": "A", "data_pregao": "2024-01-02", "preult": 10.0, "voltot": 1000.0},
        {"codneg": "B", "data_pregao": "2024-01-02", "preult": 20.0, "voltot": 2000.0},
    ]
    r1 = carregar_parquet(regs, base, fonte="b3", tipo_dado="cotahist",
                          chave_deduplicacao="codneg", chave_data="data_pregao")
    assert r1.registros_inseridos == 2
    # Reprocessa o MESMO lote -> idempotentes por chave, nenhum duplicado novo
    r2 = carregar_parquet(regs, base, fonte="b3", tipo_dado="cotahist",
                          chave_deduplicacao="codneg", chave_data="data_pregao")
    assert r2.registros_inseridos == 0
    assert r2.duplicados_ignorados == 2
    # Adiciona uma linha nova em 2024 e recarrega: aditivo (não perde A/B, inclui C)
    regs2 = regs + [{"codneg": "C", "data_pregao": "2024-01-03", "preult": 30.0, "voltot": 3000.0}]
    r3 = carregar_parquet(regs2, base, fonte="b3", tipo_dado="cotahist",
                          chave_deduplicacao="codneg", chave_data="data_pregao")
    assert r3.registros_inseridos == 1  # só C
    import duckdb

    pq = str(base / "b3" / "cotahist" / "ano=*" / "*.parquet")
    df = duckdb.connect().execute(
        f"SELECT COUNT(*) n FROM read_parquet('{pq}')"
    ).fetchdf()
    assert df["n"][0] == 3  # A, B, C sem duplicatas
    # Substituição do ano via atualizar_ano preserva 2025
    regs_2025 = [{"codneg": "Z", "data_pregao": "2025-01-02", "preult": 50.0, "voltot": 5000.0}]
    carregar_parquet(regs_2025, base, fonte="b3", tipo_dado="cotahist",
                     chave_deduplicacao="codneg", chave_data="data_pregao")
    novos_2024 = regs2 + [{"codneg": "D", "data_pregao": "2024-01-04", "preult": 60.0, "voltot": 6000.0}]
    atualizar_ano(novos_2024, base, fonte="b3", tipo_dado="cotahist", ano=2024)
    df2 = duckdb.connect().execute(
        f"SELECT data_pregao, codneg FROM read_parquet('{pq}') ORDER BY data_pregao"
    ).fetchdf()
    assert "2024-01-04" in set(df2["data_pregao"])  # 2024 atualizado
    assert "2025-01-02" in set(df2["data_pregao"])  # 2025 preservado
    # 2024 substituído: A,B,C,D (4), sem duplicatas de A/B antigos
    n2024 = (df2["data_pregao"].astype(str).str.startswith("2024")).sum()
    assert n2024 == 4


def test_schema_postgres_idempotente(tmp_path: Path):
    """Schema SQL é idempotente e contém as tabelas e metadados PIT essenciais."""
    caminho = tmp_path / "schema.sql"
    criar_schema_postgres(caminho)
    sql = caminho.read_text(encoding="utf-8")
    for tabela in ("ativos", "manifestos", "eventos_corporativos", "fundamental_dados"):
        assert f"CREATE TABLE IF NOT EXISTS {tabela}" in sql
    # Metadados PIT e retificação/versão
    assert "data_divulgacao" in sql
    assert "data_disponibilizacao" in sql
    assert "retificacao" in sql
    assert "versao_documento" in sql
    # Idempotência: CREATE IF NOT EXISTS presente
    assert sql.count("CREATE TABLE IF NOT EXISTS") >= 4
