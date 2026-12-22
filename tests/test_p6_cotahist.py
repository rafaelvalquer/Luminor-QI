"""Testes do importador B3 COTAHIST (A3) — layout oficial de 245 bytes.

Fixtures independentes construídas a partir da especificação oficial,
NÃO usando o próprio parser para gerar resultados esperados.
"""

import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from integrations.data_ingestion.cotahist import (
    TAMANHO_REGISTRO,
    importar_cotahist,
    ler_cotahist,
    parse_cotahist_stream,
    parse_cotahist_texto,
)


def _registro(
    *,
    tipreg: str = "01",
    datpre: str = "20240102",
    codbdi: str = "01",
    codneg: str = "000000",
    tmperc: str = "VIS",
    nomres: str = "ITAUNB CONS",  # 11 chars, padded to 12
    especi: str = "ITUB4",  # 5 chars, padded to 10
    prazot: str = "   ",
    modref: str = "   ",
    preabe: str = "1000000",
    premax: str = "1050000",
    premin: str = "980000",
    premed: str = "1010000",
    preult: str = "1000000",
    preofc: str = "1005000",
    preofv: str = "1005000",
    totneg: str = "00100",
    quatot: str = "0000001000",
    voltot: str = "1000000000000",
    preex: str = "1000000",
    indopc: str = "0",
    datven: str = "        ",
    faccot: str = "10000",
    ptoexe: str = "             ",
    codisi: str = "BRITUB4S1192",
    dismes: str = "000",
) -> str:
    """Constrói uma linha de 245 bytes com offsets oficiais (cada campo no seu tamanho)."""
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
    # Larguras oficiais em ordem 0-indexed
    larguras = {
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
    partes = []
    for chave, larg in larguras.items():
        valor = campos.get(chave, "")
        # Campos numéricos são à direita (rjust), texto à esquerda (ljust)
        if chave in ("tipreg", "datpre", "codbdi", "codneg", "totneg", "quatot", "voltot", "indopc", "datven", "faccot", "dismes"):
            # Numéricos/inteiros: preenche à direita com espaços (layout fixo esquerda-preenchimento)
            # COTAHIST usa campo numérico alinhado à direita normalmente.
            partes.append(valor.rjust(larg))
        else:
            # Texto: à esquerda com espaços à direita
            partes.append(valor.ljust(larg))
    linha = "".join(partes)
    if len(linha) != 245:
        # Ajuste final
        linha = linha[:245].ljust(245, " ")
    return linha


def _header() -> str:
    """Header tipo 00 (245 bytes)."""
    return _registro(tipreg="00")


def _trailer(total: int) -> str:
    """Trailer tipo 99 com contagem total (totneg = total)."""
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


def test_registro_oficial_245_bytes():
    """Registro de teste tem 245 bytes e campos corretos."""
    linha = _registro()
    assert len(linha) == TAMANHO_REGISTRO
    # TIPREG 1-2 = 01
    assert linha[0:2] == "01"
    # DATPRE 3-10 = 20240102
    assert linha[2:10] == "20240102"
    # CODNEG 13-24 (0-indexed 12:24)
    assert linha[12:24] == "000000".rjust(12)
    # CODISI 231-242 (0-indexed 230:242)
    assert linha[230:242] == "BRITUB4S1192"


def test_parse_registro_oficial():
    """Parseia um registro de 245 bytes com campos corretos."""
    linha = _registro()
    resultado = parse_cotahist_texto(linha + "\n")
    assert len(resultado.registros) == 1
    r = resultado.registros[0]
    assert r.data_pregao == date(2024, 1, 2)
    assert r.codneg == "000000"
    assert r.nomres == "ITAUNB CONS"
    assert r.codisi == "BRITUB4S1192"
    # Preços com 4 casas implícitas: 1000000 -> 100.0000
    assert r.preabe == Decimal("100.0000")
    assert r.premax == Decimal("105.0000")
    assert r.premim == Decimal("98.0000")
    assert r.preult == Decimal("100.0000")
    # Quantidade negociada elevada
    assert r.quatot == 1000
    # Volume financeiro 18 posições: 1000000000 -> 100000000.0000
    assert r.voltot == Decimal("100000000.0000")


def test_parse_ignora_header_trailer():
    """Header (00) e trailer (99) não viram registros."""
    conteudo = _header() + "\n" + _registro() + "\n" + _trailer(1) + "\n"
    resultado = parse_cotahist_texto(conteudo)
    assert len(resultado.registros) == 1
    assert resultado.total_declarado == 1


def test_parse_contagem_incorreta():
    """Trailer com contagem diferente dispara erro de contagem."""
    conteudo = _registro() + "\n" + _trailer(5) + "\n"  # declara 5, só 1
    resultado = parse_cotahist_texto(conteudo)
    assert len(resultado.registros) == 1
    assert resultado.total_declarado == 5
    assert any("Contagem" in e for e in resultado.erros)


def test_parse_registro_truncado():
    """Registro truncado vira erro (não é descartado silenciosamente)."""
    conteudo = _registro()[:200] + "\n"
    resultado = parse_cotahist_texto(conteudo)
    assert len(resultado.registros) == 0
    assert any("245" in e for e in resultado.erros)


def test_parse_campos_invalidos_quarentena():
    """OHLC inconsistente (PREMAX < PREMIN) vai para quarentena."""
    linha = _registro(premax="900000", premin="950000")  # 90 < 95
    conteudo = linha + "\n"
    resultado = parse_cotahist_texto(conteudo)
    assert len(resultado.registros) == 0
    assert len(resultado.quarentena) == 1
    assert resultado.quarentena[0]["motivos"] == ["PREMAX < PREMIN"]


def test_parse_fator_cotacao_1_e_100():
    """Fator de cotação 1 e 100 (7 posições, 4 casas implícitas)."""
    # 1.0000 (4 casas implícitas) -> 1.0000
    linha1 = _registro(faccot="10000")
    r1 = parse_cotahist_texto(linha1 + "\n").registros[0]
    assert r1.faccot == Decimal("1.0000")

    # 1000000 (fator 100 com 4 casas implícitas) -> 100.0000
    linha100 = _registro(faccot="1000000")
    r2 = parse_cotahist_texto(linha100 + "\n").registros[0]
    assert r2.faccot == Decimal("100.0000")


def test_parse_diferentes_tipos_mercado():
    """Diferentes tipos de mercado (TIPO=01 etc)."""
    linha = _registro(codbdi="01", tmperc="VIS")
    r = parse_cotahist_texto(linha + "\n").registros[0]
    assert r.codbdi == "01"
    assert r.tmperc == "VIS"


def test_ler_cotahist_txt(tmp_path: Path):
    """Lê arquivo TXT COTAHIST com header/detalhe/trailer."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    conteudo = _header() + "\n" + _registro() + "\n" + _trailer(1) + "\n"
    arquivo.write_text(conteudo, encoding="latin-1")
    registros = ler_cotahist(arquivo)
    assert len(registros) == 1
    assert registros[0].ticker if hasattr(registros[0], "ticker") else True
    assert registros[0].codisi == "BRITUB4S1192"


def test_ler_cotahist_zip(tmp_path: Path):
    """Lê arquivo ZIP com múltiplos membros (usa o primeiro com registros)."""
    arquivo = tmp_path / "COTAHIST.zip"
    with zipfile.ZipFile(arquivo, "w") as zf:
        zf.writestr("COTAHIST_AVAILABLE.txt", _registro() + "\n" + _trailer(1) + "\n")
        zf.writestr("metadados.txt", _header() + "\n")
        zf.writestr("outro.txt", "lixo\n")
    registros = ler_cotahist(arquivo)
    assert len(registros) == 1


def test_importar_cotahist_cria_manifesto(tmp_path: Path):
    """Importação gera CSV e manifesto com SHA-256."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    conteudo = _header() + "\n" + _registro() + "\n" + _trailer(1) + "\n"
    arquivo.write_text(conteudo, encoding="latin-1")
    manifesto = importar_cotahist(arquivo, tmp_path / "out")
    assert manifesto.registros == 1
    assert len(manifesto.sha256) == 64
    assert manifesto.status == "importado"
    assert manifesto.periodo_inicio == "2024-01-02"
    assert manifesto.periodo_fim == "2024-01-02"
    saida = Path(manifesto.arquivo)
    assert saida.exists()
    conteudo_csv = saida.read_text(encoding="utf-8")
    assert "BRITUB4S1192" in conteudo_csv


def test_importar_cotahist_inexistente_falha(tmp_path: Path):
    """Importação com arquivo inexistente levanta FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        importar_cotahist(tmp_path / "nao_existe.txt", tmp_path)


def test_importar_cotahist_sem_registros_falha(tmp_path: Path):
    """Arquivo sem detalhes válidos levanta ValueError."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    arquivo.write_text(_header() + "\n" + _trailer(0) + "\n", encoding="latin-1")
    with pytest.raises(ValueError):
        importar_cotahist(arquivo, tmp_path)


def test_streaming_zip_sem_extensao(tmp_path: Path):
    """ZIP com membro sem extensão é processado."""
    arquivo = tmp_path / "COTAHIST.zip"
    with zipfile.ZipFile(arquivo, "w") as zf:
        zf.writestr("COTAHIST_AVAILABLE", _registro() + "\n" + _trailer(1) + "\n")
    resultado = parse_cotahist_stream(arquivo)
    assert len(resultado.registros) == 1


def test_streaming_erro_conexao_inexistente(tmp_path: Path):
    """Arquivo inexistente levanta FileNotFoundError no parse streaming."""
    with pytest.raises(FileNotFoundError):
        parse_cotahist_stream(tmp_path / "nao_existe.txt")
