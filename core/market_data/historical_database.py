"""Banco histórico (Parquet/DuckDB + PostgreSQL) — ingestão e organização.

Camadas: RAW (originais imutáveis) → VALIDATED → NORMALIZED → CURATED (Parquet
particionado) + metadados/manifestos (PostgreSQL quando disponível).

Princípios:
- SHA-256 para deduplicação e integridade.
- Versionamento e retomada (manifesto por (fonte, arquivo_hash)).
- Quarentena para registros inválidos/sem evidência de disponibilidade temporal.
- NÃO gera dados sintéticos: só importa o que for fornecido/legítimo.
- Parquet particionado por (fonte, tipo, ano) para grandes volumes.
- Schema PostgreSQL idempotente para ativos/candles/eventos/manifestos/auditoria.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Schema PostgreSQL (idempotente)
# ---------------------------------------------------------------------------

SCHEMA_POSTGRES_SQL = """
CREATE TABLE IF NOT EXISTS ativos (
    id UUID PRIMARY KEY,
    ticker VARCHAR(20) NOT NULL,
    isin VARCHAR(12),
    bdi VARCHAR(2),
    tipo_mercado VARCHAR(30),
    tipo_instrumento VARCHAR(30),
    nome VARCHAR(255),
    especificacao VARCHAR(30),
    moeda CHAR(3),
    cnpj VARCHAR(18),
    setor VARCHAR(100),
    subsetor VARCHAR(100),
    segmento VARCHAR(100),
    data_inicio_negociacao DATE,
    data_encerramento_negociacao DATE,
    versao INTEGER NOT NULL DEFAULT 1,
    origem VARCHAR(100) NOT NULL,
    versao_documento INTEGER,
    data_coleta TIMESTAMPTZ,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS manifestos (
    id UUID PRIMARY KEY,
    fonte VARCHAR(50) NOT NULL,
    arquivo_hash VARCHAR(64) NOT NULL,
    arquivo_nome VARCHAR(255) NOT NULL,
    registros INTEGER NOT NULL,
    estado VARCHAR(30) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (fonte, arquivo_hash)
);
CREATE TABLE IF NOT EXISTS eventos_corporativos (
    id UUID PRIMARY KEY,
    ativo_id UUID,
    ticker VARCHAR(20),
    tipo VARCHAR(30),
    valor_por_acao DECIMAL(18,4),
    fator_ajuste DECIMAL(18,4),
    data_anuncio DATE,
    data_aprovacao DATE,
    data_com DATE,
    data_ex DATE,
    data_pagamento DATE,
    data_referencia DATE,
    data_divulgacao DATE,
    data_disponibilizacao DATE,
    data_coleta TIMESTAMPTZ,
    versao INTEGER NOT NULL DEFAULT 1,
    versao_documento INTEGER,
    origem VARCHAR(100) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS fundamental_dados (
    id UUID PRIMARY KEY,
    ativo_id UUID,
    ticker VARCHAR(20),
    periodo VARCHAR(10),
    ano INTEGER,
    trimestre INTEGER,
    data_referencia DATE NOT NULL,
    data_divulgacao DATE,
    data_entrega DATE,
    data_disponibilizacao DATE,
    data_coleta TIMESTAMPTZ,
    versao_documento INTEGER,
    retificacao INTEGER NOT NULL DEFAULT 0,
    receita DECIMAL(18,4),
    lucro_bruto DECIMAL(18,4),
    lucro_operacional DECIMAL(18,4),
    lucro_liquido DECIMAL(18,4),
    ebitda DECIMAL(18,4),
    patrimonio_liquido DECIMAL(18,4),
    ativos_totais DECIMAL(18,4),
    passivos DECIMAL(18,4),
    divida_bruta DECIMAL(18,4),
    caixa DECIMAL(18,4),
    fco DECIMAL(18,4),
    fci DECIMAL(18,4),
    fcf_financiamento DECIMAL(18,4),
    capex DECIMAL(18,4),
    quantidade_acoes DECIMAL(18,4),
    origem VARCHAR(100) NOT NULL,
    criado_em TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_manifestos_fonte_hash ON manifestos (fonte, arquivo_hash);
CREATE INDEX IF NOT EXISTS ix_fund_ativo_periodo ON fundamental_dados (ativo_id, ano, trimestre);
CREATE INDEX IF NOT EXISTS ix_fund_data_divulgacao ON fundamental_dados (data_divulgacao);
"""


# ---------------------------------------------------------------------------
# Carga Parquet (grandes volumes, particionado por fonte/tipo/ano)
# ---------------------------------------------------------------------------


@dataclass
class ResultadoCarga:
    """Resultado da carga de um lote de registros para o banco histórico."""

    fonte: str
    tipo_dado: str
    registros_inseridos: int = 0
    duplicados_ignorados: int = 0
    em_quarentena: int = 0
    arquivo_parquet: str | None = None
    hash_lote: str = ""
    estado: str = "BLOQUEADO"
    observacoes: list[str] = field(default_factory=list)


def _normalizar_registro(reg: dict[str, Any]) -> dict[str, Any]:
    """Normaliza um registro para as colunas do Parquet, com Decimal como float."""
    out: dict[str, Any] = dict(reg)
    for k, v in list(out.items()):
        if isinstance(v, Decimal):
            out[k] = float(v)
    return out


def carregar_parquet(  # noqa: C901
    registros: list[dict[str, Any]],
    pasta_curated: Path,
    fonte: str,
    tipo_dado: str,
    chave_deduplicacao: str = "ticker",
    chave_data: str | None = "data",
) -> ResultadoCarga:
    """Carrega registros em Parquet particionado, deduplicando por hash.

    Grava em pasta_curated/<fonte>/<tipo_dado>/ano=<ano>/... .parquet.
    Retorna resultado com contagens e hash do lote. Nunca cria dados sintéticos.
    """
    if not registros:
        return ResultadoCarga(
            fonte=fonte,
            tipo_dado=tipo_dado,
            estado="BLOQUEADO",
            observacoes=["Lote vazio; nada a carregar."],
        )

    # Hash do lote (para versionamento/retomada)
    hash_lote = hashlib.sha256(
        json.dumps(
            [{k: str(v) for k, v in _normalizar_registro(r).items()} for r in registros],
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()

    # Deduplicação por (chave, data) se existirem
    vistos: dict[tuple[Any, str], dict[str, Any]] = {}
    dup = 0
    quarentena = 0
    para_parquet: list[dict[str, Any]] = []
    for reg in registros:
        r = _normalizar_registro(reg)
        # Checagem mínima de quarentena: preços negativos/OHLC inválido -> quarentena
        if tipo_dado == "candles" and not _candle_valido(r):
            quarentena += 1
            continue
        if chave_data and chave_data in r and r[chave_data] is not None:
            try:
                ano = int(str(r[chave_data])[:4])
            except Exception:
                ano = 0
            key = (r.get(chave_deduplicacao), str(r[chave_data])[:10])
        else:
            ano = 0
            key = (r.get(chave_deduplicacao), hash_lote)
        if key in vistos:
            dup += 1
            continue
        vistos[key] = r
        r["_ano"] = ano
        para_parquet.append(r)

    if not para_parquet:
        return ResultadoCarga(
            fonte=fonte,
            tipo_dado=tipo_dado,
            registros_inseridos=0,
            duplicados_ignorados=dup,
            em_quarentena=quarentena,
            hash_lote=hash_lote,
            estado="VALIDADO",
            observacoes=["Nenhum registro novo após deduplicação/quarentena."],
        )

    # Particiona por ano e escreve Parquet via DuckDB.
    # Idempotência por ano: remove partições existentes do ano antes de gravar,
    # para evitar duplicatas ao reprocessar um ano (reimportação incremental).
    import pandas as pd  # type: ignore[import-untyped]

    df = pd.DataFrame(para_parquet)
    df["_fonte"] = fonte
    df["_tipo"] = tipo_dado
    arquivos = []
    for ano, grupo in df.groupby("_ano"):
        sub = pasta_curated / fonte / tipo_dado / f"ano={ano}"
        sub.mkdir(parents=True, exist_ok=True)
        # Remove partições anteriores do mesmo ano (idempotência)
        for antigo in sub.glob("*.parquet"):
            try:
                antigo.unlink()
            except OSError:
                pass
        destino = sub / f"part-{hash_lote[:12]}.parquet"
        # Escreve com DuckDB para Parquet
        con = duckdb.connect()
        try:
            con.register("_df", grupo.drop(columns=["_ano"]))
            con.execute(f"COPY _df TO '{destino.as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        finally:
            con.close()
        arquivos.append(destino)

    return ResultadoCarga(
        fonte=fonte,
        tipo_dado=tipo_dado,
        registros_inseridos=len(para_parquet),
        duplicados_ignorados=dup,
        em_quarentena=quarentena,
        arquivo_parquet=str(arquivos[0]) if arquivos else None,
        hash_lote=hash_lote,
        estado="IMPORTADO",
        observacoes=[f"partições={len(arquivos)}"],
    )


def _candle_valido(reg: dict[str, Any]) -> bool:
    """Validação mínima de candle: preços positivos, OHLC consistente (nao negativo)."""
    try:
        abertura = float(reg.get("abertura") or 0)
        maxima = float(reg.get("maxima") or 0)
        minima = float(reg.get("minima") or 0)
        fechamento = float(reg.get("fechamento") or 0)
        volume = float(reg.get("volume") or 0)
    except (TypeError, ValueError):
        return False
    if abertura <= 0 or maxima <= 0 or minima <= 0 or fechamento <= 0:
        return False
    if maxima < minima:
        return False
    if minima > min(abertura, fechamento) or maxima < max(abertura, fechamento):
        # OHLC estrito: max>=max(a,c), min<=min(a,c)
        return False
    if volume < 0:
        return False
    return True


def criar_schema_postgres(caminho_sql: Path) -> None:
    """Grava o schema PostgreSQL idempotente em arquivo SQL (para aplicação)."""
    caminho_sql.parent.mkdir(parents=True, exist_ok=True)
    caminho_sql.write_text(SCHEMA_POSTGRES_SQL, encoding="utf-8")


__all__ = [
    "SCHEMA_POSTGRES_SQL",
    "ResultadoCarga",
    "carregar_parquet",
    "criar_schema_postgres",
    "sha256_arquivo",
]
