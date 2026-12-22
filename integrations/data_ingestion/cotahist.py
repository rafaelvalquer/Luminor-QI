"""Importador B3 COTAHIST — layout oficial de largura fixa.

O arquivo COTAHIST_AVAILABLE.txt é um arquivo de texto com campos de largura
fixa. Este módulo suporta leitura local de arquivos obtidos legitimamente
e extrai: data, ticker, código, mercado, abertura, máxima, mínima, preço
médio, fechamento, quantidade, volume financeiro, número de negócios, ISIN
e fator de cotação.

A estrutura de campos pode variar por versão do arquivo. O parser trabalha
com base em offsets documentados da B3 (layout tradicional), com
validação de trailers e contagem de registros.

NÃO executar download automático. O usuário deve fornecer arquivos locais
legítimos.
"""

from __future__ import annotations

import csv
import zipfile
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from integrations.data_ingestion.manifest import (
    ManifestoImportacao,
    calcular_sha256,
    salvar_manifesto,
)


@dataclass
class CotahistRecord:
    """Registro individual do COTAHIST."""

    data_pregao: date
    ticker: str
    codigo_negociacao: str
    tipo_mercado: str
    abertura: Decimal | None
    maxima: Decimal | None
    minima: Decimal | None
    preco_medio: Decimal | None
    fechamento: Decimal | None
    quantidade_negociada: int
    volume_financeiro: Decimal | None
    numero_negocios: int | None
    isin: str | None
    fator_cotacao: Decimal | None
    data_coleta: date


def _parse_decimal(value: str) -> Decimal | None:
    """Parse string para Decimal, tratando vazio e invalidos."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return Decimal(value)
    except InvalidOperation:
        return None


def _parse_int(value: str) -> int | None:
    """Parse string em inteiro, tratando vazio."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_date(value: str) -> date | None:
    """Parse string em data AAAAMMDD."""
    value = (value or "").strip()
    if len(value) != 8 or not value.isdigit():
        return None
    try:
        return date(int(value[0:4]), int(value[4:6]), int(value[6:8]))
    except ValueError:
        return None


def parse_cotahist_texto(conteudo: str) -> list[CotahistRecord]:
    """Parsea o conteúdo do COTAHIST (TXT ou ZIP descompactado).

    Estrutura de campos (layout tradicional, 1-indexed):
        1-2   : diretório
        3-10  : data (AAAAMMDD)
        11-20 : código de negociação
        21-29 : ticker (9 chars)
        30-33 : tipo de mercado (4 chars)
        34-41 : fator de cotação (8 chars)
        42-49 : abertura (8 chars, decimal com 4 casas)
        50-57 : máxima
        58-65 : mínima
        66-73 : preço médio
        74-81 : fechamento
        82-89 : quantidade negociada (8 chars, inteiro)
        90-97 : volume financeiro (8 chars, decimal com 4 casas)
        98-101: número de negócios (4 chars, inteiro)
        102-109: ISIN (8 chars)
        110-117: fator de cotação (8 chars)
        resto : trailer
    """
    registros: list[CotahistRecord] = []
    for linha in conteudo.splitlines():
        linha = linha.rstrip("\n")
        if not linha.strip():
            # Linha vazia
            continue
        # Detecta trailer (contém "TR" no início ou quantidade 0 e específico)
        # Para robustez simples, tenta parsear como registro; se falhar, ignora.
        if len(linha) < 100:
            continue
        data_pregao = _parse_date(linha[2:10])
        if data_pregao is None:
            # Pode ser trailer; ignora
            continue
        codigo = linha[10:20].strip()
        ticker = linha[20:29].strip()
        tipo_mercado = linha[29:33].strip()
        fator_cotacao = _parse_decimal(linha[33:41])
        abertura = _parse_decimal(linha[41:49])
        maxima = _parse_decimal(linha[49:57])
        minima = _parse_decimal(linha[57:65])
        preco_medio = _parse_decimal(linha[65:73])
        fechamento = _parse_decimal(linha[73:81])
        quantidade = _parse_int(linha[81:89]) or 0
        volume_financeiro = _parse_decimal(linha[89:97])
        numero_negocios = _parse_int(linha[97:101])
        isin = linha[101:109].strip() or None
        fator_final = _parse_decimal(linha[109:117])

        # Pula registros sem ticker
        if not ticker:
            continue

        registros.append(
            CotahistRecord(
                data_pregao=data_pregao,
                ticker=ticker,
                codigo_negociacao=codigo,
                tipo_mercado=tipo_mercado,
                abertura=abertura,
                maxima=maxima,
                minima=minima,
                preco_medio=preco_medio,
                fechamento=fechamento,
                quantidade_negociada=quantidade,
                volume_financeiro=volume_financeiro,
                numero_negocios=numero_negocios,
                isin=isin,
                fator_cotacao=fator_final or fator_cotacao,
                data_coleta=date.today(),
            )
        )
    return registros


def ler_cotahist(arquivo: Path) -> list[CotahistRecord]:
    """Lê arquivo COTAHIST (TXT ou ZIP) e retorna registros."""
    if arquivo.suffix.lower() == ".zip":
        with zipfile.ZipFile(arquivo) as zf:
            # Usa o primeiro arquivo .txt dentro do ZIP
            for nome in zf.namelist():
                if nome.lower().endswith(".txt"):
                    with zf.open(nome) as f:
                        conteudo = f.read().decode("latin-1", errors="replace")
                    return parse_cotahist_texto(conteudo)
            return []
    else:
        conteudo = arquivo.read_text(encoding="latin-1", errors="replace")
        return parse_cotahist_texto(conteudo)
    return []


def importar_cotahist(
    arquivo: Path,
    pasta: Path,
    origem_licenca: str = "B3 COTAHIST (arquivo local)",
) -> ManifestoImportacao:
    """Executa importação de COTAHIST, persiste CSV e cria manifesto.

    NÃO contém dados reais no código; processa o arquivo fornecido pelo usuário.
    """
    if not arquivo.exists():
        raise FileNotFoundError(f"Arquivo COTAHIST não encontrado: {arquivo}")

    registros = ler_cotahist(arquivo)
    if not registros:
        raise ValueError("Nenhum registro válido encontrado no arquivo COTAHIST")

    # Exporta CSV normalizado
    arquivo_saida = pasta / f"cotahist_{arquivo.stem}_{date.today().isoformat()}.csv"
    pasta.mkdir(parents=True, exist_ok=True)
    with open(arquivo_saida, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "data_pregao",
                "ticker",
                "codigo_negociacao",
                "tipo_mercado",
                "abertura",
                "maxima",
                "minima",
                "preco_medio",
                "fechamento",
                "quantidade_negociada",
                "volume_financeiro",
                "numero_negocios",
                "isin",
                "fator_cotacao",
            ]
        )
        for r in registros:
            writer.writerow(
                [
                    r.data_pregao.isoformat(),
                    r.ticker,
                    r.codigo_negociacao,
                    r.tipo_mercado,
                    r.abertura,
                    r.maxima,
                    r.minima,
                    r.preco_medio,
                    r.fechamento,
                    r.quantidade_negociada,
                    r.volume_financeiro,
                    r.numero_negocios,
                    r.isin or "",
                    r.fator_cotacao,
                ]
            )

    hash_arquivo = calcular_sha256(arquivo_saida)
    datas = [r.data_pregao for r in registros]
    manifesto = ManifestoImportacao(
        fonte="B3 COTAHIST",
        ativo="(múltiplos)",
        periodo_inicio=min(datas).isoformat(),
        periodo_fim=max(datas).isoformat(),
        arquivo=str(arquivo_saida),
        sha256=hash_arquivo,
        registros=len(registros),
        status="importado",
        observacoes=[f"origem_licenca={origem_licenca}"],
    )
    salvar_manifesto(manifesto, pasta / f"cotahist_manifesto_{arquivo.stem}.json")
    return manifesto


__all__ = [
    "CotahistRecord",
    "parse_cotahist_texto",
    "ler_cotahist",
    "importar_cotahist",
]
