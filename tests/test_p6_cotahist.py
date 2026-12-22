"""Testes do importador B3 COTAHIST (A3)."""

import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from integrations.data_ingestion.cotahist import (
    CotahistRecord,
    importar_cotahist,
    ler_cotahist,
    parse_cotahist_texto,
)


def _linha_cotahist(
    data: str = "20240102",
    codigo: str = "000000",
    ticker: str = "ITUB4",
    tipo_mercado: str = "VIST",
    fator: str = "1.0000",
    abertura: str = "100.0000",
    maxima: str = "105.0000",
    minima: str = "98.0000",
    preco_medio: str = "101.0000",
    fechamento: str = "100.0000",
    quantidade: str = "1000",
    volume_financeiro: str = "100.0000",
    num_negocios: str = "100",
    isin: str = "BRITUB41",
) -> str:
    """Constrói uma linha no layout COTAHIST (largura fixa, 2 dígitos dir)."""
    return (
        "  "  # 1-2 diretório (2 dígitos)
        f"{data}"  # 3-10 data AAAAMMDD (8)
        f"{codigo:>10}"  # 11-20 código de negociação (10)
        f"{ticker:<9}"  # 21-29 ticker (9)
        f"{tipo_mercado:<4}"  # 30-33 tipo mercado (4)
        f"{fator:>8}"  # 34-41 fator cotação (8)
        f"{abertura:>8}"  # 42-49 abertura (8)
        f"{maxima:>8}"  # 50-57 máxima (8)
        f"{minima:>8}"  # 58-65 mínima (8)
        f"{preco_medio:>8}"  # 66-73 preço médio (8)
        f"{fechamento:>8}"  # 74-81 fechamento (8)
        f"{quantidade:>8}"  # 82-89 quantidade (8)
        f"{volume_financeiro:>8}"  # 90-97 volume financeiro (8)
        f"{num_negocios:>4}"  # 98-101 num negócios (4)
        f"{isin:<8}"  # 102-109 ISIN (8)
        f"{'1.0000':>8}"  # 110-117 fator cotação final (8)
    )


def test_parse_cotahist_texto_basico():
    """Parseia uma linha de COTAHIST e extrai campos."""
    linha = _linha_cotahist()
    registros = parse_cotahist_texto(linha + "\n")
    assert len(registros) == 1
    r = registros[0]
    assert isinstance(r, CotahistRecord)
    assert r.data_pregao == date(2024, 1, 2)
    assert r.ticker == "ITUB4"
    assert r.abertura == Decimal("100.0000")
    assert r.fechamento == Decimal("100.0000")
    assert r.quantidade_negociada == 1000
    assert r.isin == "BRITUB41"


def test_parse_cotahist_texto_ignora_trailer_curto():
    """Linhas curtas (trailers) são ignoradas."""
    conteudo = "X\n" + _linha_cotahist() + "\n" + "TRAILER\n"
    registros = parse_cotahist_texto(conteudo)
    assert len(registros) == 1


def test_ler_cotahist_txt(tmp_path: Path):
    """Lê arquivo TXT COTAHIST."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    arquivo.write_text(_linha_cotahist() + "\n", encoding="latin-1")
    registros = ler_cotahist(arquivo)
    assert len(registros) == 1
    assert registros[0].ticker == "ITUB4"


def test_ler_cotahist_zip(tmp_path: Path):
    """Lê arquivo ZIP com TXT interno."""
    arquivo = tmp_path / "COTAHIST.zip"
    texto = _linha_cotahist() + "\n"
    with zipfile.ZipFile(arquivo, "w") as zf:
        zf.writestr("COTAHIST_AVAILABLE.txt", texto)
    registros = ler_cotahist(arquivo)
    assert len(registros) == 1


def test_importar_cotahist_cria_manifesto(tmp_path: Path):
    """Importação gera CSV e manifesto com SHA-256."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    arquivo.write_text(_linha_cotahist() + "\n", encoding="latin-1")
    manifesto = importar_cotahist(arquivo, tmp_path / "out")
    assert manifesto.registros == 1
    assert len(manifesto.sha256) == 64
    assert manifesto.status == "importado"
    assert manifesto.periodo_inicio == "2024-01-02"
    assert manifesto.periodo_fim == "2024-01-02"
    # Verifica CSV existiu
    saida = Path(manifesto.arquivo)
    assert saida.exists()
    conteudo = saida.read_text(encoding="utf-8")
    assert "ITUB4" in conteudo
    assert "2024-01-02" in conteudo


def test_importar_cotahist_inexistente_falha(tmp_path: Path):
    """Importação com arquivo inexistente levanta FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        importar_cotahist(tmp_path / "nao_existe.txt", tmp_path)


def test_importar_cotahist_sem_registros_falha(tmp_path: Path):
    """Arquivo sem registros válidos levanta ValueError."""
    arquivo = tmp_path / "COTAHIST_AVAILABLE.txt"
    arquivo.write_text("TRAILER\nX\n", encoding="latin-1")
    with pytest.raises(ValueError):
        importar_cotahist(arquivo, tmp_path)
