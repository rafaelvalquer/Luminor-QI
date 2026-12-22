"""Testes do Data Ingestion Engine (A3) com dados sintéticos."""

import json
from datetime import date
from pathlib import Path

from integrations.data_ingestion.importer import (
    exportar_csv,
    gerar_candles_sinteticos,
    importar_candles_sinteticos,
)


def test_gerar_candles_sinteticos_deterministico(tmp_path: Path):
    c1 = gerar_candles_sinteticos("ITUB4", date(2024, 1, 2), date(2024, 1, 10))
    c2 = gerar_candles_sinteticos("ITUB4", date(2024, 1, 2), date(2024, 1, 10))
    assert len(c1) == len(c2)
    assert [c.fechamento for c in c1] == [c.fechamento for c in c2]
    assert all(c.ticker == "ITUB4" for c in c1)


def test_exportar_csv(tmp_path: Path):
    candles = gerar_candles_sinteticos("PETR4", date(2024, 1, 2), date(2024, 1, 5))
    arquivo = tmp_path / "x.csv"
    exportar_csv(candles, arquivo)
    conteudo = arquivo.read_text(encoding="utf-8").splitlines()
    assert conteudo[0].startswith("ticker,data")
    assert len(conteudo) == len(candles) + 1


def test_importar_sintetico_manifesto_hash(tmp_path: Path):
    manifesto = importar_candles_sinteticos(
        "BBAS3",
        date(2024, 1, 2),
        date(2024, 1, 10),
        tmp_path,
    )
    assert manifesto.status == "importado"
    assert manifesto.registros > 0
    assert len(manifesto.sha256) == 64
    caminho = tmp_path / f"{manifesto.ativo}_manifesto.json"
    assert caminho.exists()
    data = json.loads(caminho.read_text(encoding="utf-8"))
    assert data["sha256"] == manifesto.sha256
