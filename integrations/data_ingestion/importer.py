"""Importador sintético para testes técnicos de ingestão.

NÃO representa dados reais da B3. Serve para validar manifestos,
checksums, deduplicação e exportação determinística.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from integrations.data_ingestion.manifest import (
    ManifestoImportacao,
    calcular_sha256,
    salvar_manifesto,
)


@dataclass
class CandleBruto:
    """Candle bruto sintético."""

    ticker: str
    data: date
    abertura: float
    maxima: float
    minima: float
    fechamento: float
    volume: int


def gerar_candles_sinteticos(
    ticker: str,
    inicio: date,
    fim: date,
    preco_inicial: float = 100.0,
    passo: float = 0.10,
) -> list[CandleBruto]:
    """Gera candles determinísticos (sem dados reais)."""
    candles: list[CandleBruto] = []
    preco = preco_inicial
    dia = inicio
    while dia <= fim:
        if dia.weekday() < 5:  # dias úteis simplificados
            abertura = preco
            maxima = preco + 1.0
            minima = preco - 1.0
            fechamento = preco + passo
            candles.append(CandleBruto(ticker, dia, abertura, maxima, minima, fechamento, 1000))
            preco = fechamento
        dia += timedelta(days=1)
    return candles


def exportar_csv(candles: list[CandleBruto], destino: Path) -> None:
    """Exporta candles sintéticos para CSV (sem dados reais)."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    linhas = ["ticker,data,abertura,maxima,minima,fechamento,volume"]
    for c in candles:
        linhas.append(
            f"{c.ticker},{c.data.isoformat()},{c.abertura},{c.maxima},{c.minima},{c.fechamento},{c.volume}"
        )
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def importar_candles_sinteticos(
    ticker: str,
    inicio: date,
    fim: date,
    pasta: Path,
) -> ManifestoImportacao:
    """Executa a importação sintética, persiste CSV e cria manifesto com SHA-256."""
    arquivo = pasta / f"{ticker}_{inicio.isoformat()}_{fim.isoformat()}.csv"
    candles = gerar_candles_sinteticos(ticker, inicio, fim)
    exportar_csv(candles, arquivo)
    hash_arquivo = calcular_sha256(arquivo)
    manifesto = ManifestoImportacao(
        fonte="sintetico",
        ativo=ticker,
        periodo_inicio=inicio.isoformat(),
        periodo_fim=fim.isoformat(),
        arquivo=str(arquivo),
        sha256=hash_arquivo,
        registros=len(candles),
        status="importado",
    )
    salvar_manifesto(manifesto, pasta / f"{ticker}_manifesto.json")
    return manifesto


__all__ = [
    "CandleBruto",
    "gerar_candles_sinteticos",
    "exportar_csv",
    "importar_candles_sinteticos",
]
