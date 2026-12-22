"""Pipeline de ingestão: RAW → VALIDATED → NORMALIZED → CURATED.

Orquestra as quatro etapas com rastreabilidade por manifesto (SHA-256),
desduplicação e retomada incremental (ignora estágios já processados).
Nunca baixa dados externos; opera apenas sobre arquivos locais fornecidos.
"""

from __future__ import annotations

import csv
import shutil
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from pathlib import Path
from typing import Any

import duckdb

from integrations.data_ingestion.cotahist import (
    CotahistRecord,
    parse_cotahist_stream,
)
from integrations.data_ingestion.cotahist import exportar_csv as exportar_csv_cotahist
from integrations.data_ingestion.importer import exportar_csv as exportar_csv_sintetico
from integrations.data_ingestion.importer import gerar_candles_sinteticos
from integrations.data_ingestion.manifest import (
    ManifestoImportacao,
    calcular_sha256,
    carregar_manifesto,
    salvar_manifesto,
)


class EstagioPipeline(str, Enum):
    RAW = "raw"
    VALIDATED = "validated"
    NORMALIZED = "normalized"
    CURATED = "curated"


@dataclass
class ResultadoEstagio:
    """Resultado de uma etapa do pipeline."""

    estagio: EstagioPipeline
    arquivo: Path | None
    manifesto: ManifestoImportacao | None
    registros: int
    sha256: str
    ignorado: bool = False  # True quando o estágio já estava processado


@dataclass
class ResultadoPipeline:
    """Resultado completo do pipeline."""

    fonte: str
    tipo: str  # "cotahist" | "sintetico"
    estagios: list[ResultadoEstagio] = field(default_factory=list)
    sucesso: bool = False
    erro: str | None = None

    @property
    def estagio_final(self) -> EstagioPipeline | None:
        if not self.estagios:
            return None
        return self.estagios[-1].estagio

    @property
    def total_registros(self) -> int:
        return sum(e.registros for e in self.estagios if e.registros)


def _caminho_estagio(pasta_base: Path, estagio: EstagioPipeline) -> Path:
    return pasta_base / estagio.value


def _ja_processado(pasta_base: Path, estagio: EstagioPipeline, sha256: str) -> bool:
    """Verifica se já existe manifesto com este SHA-256 no estágio."""
    pasta = _caminho_estagio(pasta_base, estagio)
    if not pasta.exists():
        return False
    for manifesto_path in pasta.glob("*_manifesto.json"):
        try:
            m = carregar_manifesto(manifesto_path)
            if m.sha256 == sha256:
                return True
        except Exception:
            continue
    return False


def _salvar_manifesto_estagio(
    pasta_base: Path,
    estagio: EstagioPipeline,
    sufixo: str,
    fonte: str,
    ativo: str,
    periodo_inicio: str,
    periodo_fim: str,
    arquivo: Path,
    sha256: str,
    registros: int,
    status: str,
    observacoes: list[str] | None = None,
) -> ManifestoImportacao:
    """Cria e salva um manifesto para um estágio."""
    manifesto = ManifestoImportacao(
        fonte=fonte,
        ativo=ativo,
        periodo_inicio=periodo_inicio,
        periodo_fim=periodo_fim,
        arquivo=str(arquivo),
        sha256=sha256,
        registros=registros,
        status=status,
        observacoes=observacoes or [],
    )
    salvar_manifesto(manifesto, _caminho_estagio(pasta_base, estagio) / f"{sufixo}_manifesto.json")
    return manifesto


def _etapa_raw(
    pasta_base: Path,
    arquivo: Path,
    sufixo: str,
) -> ResultadoEstagio:
    """Etapa RAW: armazena o arquivo original."""
    pasta_base.mkdir(parents=True, exist_ok=True)
    pasta_raw = _caminho_estagio(pasta_base, EstagioPipeline.RAW)
    pasta_raw.mkdir(parents=True, exist_ok=True)
    destino = pasta_raw / f"{sufixo}_raw{arquivo.suffix}"
    shutil.copy2(arquivo, destino)
    sha = calcular_sha256(destino)
    ignorado = _ja_processado(pasta_base, EstagioPipeline.RAW, sha)
    if not ignorado:
        _salvar_manifesto_estagio(
            pasta_base,
            EstagioPipeline.RAW,
            sufixo,
            fonte="arquivo_local",
            ativo=arquivo.stem,
            periodo_inicio="",
            periodo_fim="",
            arquivo=destino,
            sha256=sha,
            registros=0,
            status="raw",
        )
    return ResultadoEstagio(
        estagio=EstagioPipeline.RAW,
        arquivo=destino,
        manifesto=None,
        registros=0,
        sha256=sha,
        ignorado=ignorado,
    )


def _etapa_validated_cotahist(
    pasta_base: Path,
    arquivo: Path,
    sufixo: str,
) -> tuple[ResultadoEstagio, list[CotahistRecord]]:
    """Etapa VALIDATED: parseia e valida o COTAHIST (OHLC, trailer)."""
    resultado = parse_cotahist_stream(arquivo, validar_ohlc=True)
    pasta_validated = _caminho_estagio(pasta_base, EstagioPipeline.VALIDATED)
    pasta_validated.mkdir(parents=True, exist_ok=True)
    arquivo_saida = pasta_validated / f"{sufixo}_validated.csv"
    with open(arquivo_saida, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "data_pregao",
                "codbdi",
                "codneg",
                "tmperc",
                "nomres",
                "especi",
                "prazot",
                "modref",
                "preabe",
                "premax",
                "premim",
                "premed",
                "preult",
                "preofc",
                "preofv",
                "totneg",
                "quatot",
                "voltot",
                "preex",
                "indopc",
                "datven",
                "faccot",
                "ptoexe",
                "codisi",
                "dismes",
            ]
        )
        for r in resultado.registros:
            writer.writerow(
                [
                    r.data_pregao.isoformat(),
                    r.codbdi,
                    r.codneg,
                    r.tmperc,
                    r.nomres,
                    r.especi,
                    r.prazot,
                    r.modref,
                    r.preabe,
                    r.premax,
                    r.premim,
                    r.premed,
                    r.preult,
                    r.preofc,
                    r.preofv,
                    r.totneg,
                    r.quatot,
                    r.voltot,
                    r.preex,
                    r.indopc,
                    r.datven.isoformat() if r.datven else "",
                    r.faccot,
                    r.ptoexe,
                    r.codisi,
                    r.dismes,
                ]
            )
    sha = calcular_sha256(arquivo_saida)
    ignorado = _ja_processado(pasta_base, EstagioPipeline.VALIDATED, sha)
    manifesto = None
    if not ignorado:
        datas = [r.data_pregao for r in resultado.registros]
        manifesto = _salvar_manifesto_estagio(
            pasta_base,
            EstagioPipeline.VALIDATED,
            sufixo,
            fonte="B3 COTAHIST",
            ativo="(múltiplos)",
            periodo_inicio=min(datas).isoformat() if datas else date.today().isoformat(),
            periodo_fim=max(datas).isoformat() if datas else date.today().isoformat(),
            arquivo=arquivo_saida,
            sha256=sha,
            registros=len(resultado.registros),
            status="validado" if not resultado.erros else "validado_com_avisos",
            observacoes=[
                f"contagem_trailer={resultado.total_declarado}",
                f"quarentena={resultado.total_quarentena}",
                f"erros={len(resultado.erros)}",
            ],
        )
    return (
        ResultadoEstagio(
            estagio=EstagioPipeline.VALIDATED,
            arquivo=arquivo_saida,
            manifesto=manifesto,
            registros=len(resultado.registros),
            sha256=sha,
            ignorado=ignorado,
        ),
        resultado.registros,
    )


def _etapa_normalized_cotahist(
    pasta_base: Path,
    registros: list[CotahistRecord],
    sufixo: str,
) -> ResultadoEstagio:
    """Etapa NORMALIZED: exporta CSV normalizado."""
    pasta_normalized = _caminho_estagio(pasta_base, EstagioPipeline.NORMALIZED)
    pasta_normalized.mkdir(parents=True, exist_ok=True)
    arquivo_saida = pasta_normalized / f"{sufixo}_normalized.csv"
    exportar_csv_cotahist(registros, arquivo_saida)
    sha = calcular_sha256(arquivo_saida)
    ignorado = _ja_processado(pasta_base, EstagioPipeline.NORMALIZED, sha)
    manifesto = None
    if not ignorado and registros:
        datas = [r.data_pregao for r in registros]
        manifesto = _salvar_manifesto_estagio(
            pasta_base,
            EstagioPipeline.NORMALIZED,
            sufixo,
            fonte="B3 COTAHIST",
            ativo="(múltiplos)",
            periodo_inicio=min(datas).isoformat(),
            periodo_fim=max(datas).isoformat(),
            arquivo=arquivo_saida,
            sha256=sha,
            registros=len(registros),
            status="normalizado",
        )
    return ResultadoEstagio(
        estagio=EstagioPipeline.NORMALIZED,
        arquivo=arquivo_saida,
        manifesto=manifesto,
        registros=len(registros),
        sha256=sha,
        ignorado=ignorado,
    )


def _etapa_curated_parquet(
    pasta_base: Path,
    arquivo_csv: Path,
    sufixo: str,
) -> ResultadoEstagio:
    """Etapa CURATED: exporta CSV normalizado para Parquet via DuckDB."""
    pasta_curated = _caminho_estagio(pasta_base, EstagioPipeline.CURATED)
    pasta_curated.mkdir(parents=True, exist_ok=True)
    arquivo_saida = pasta_curated / f"{sufixo}_curated.parquet"

    con = duckdb.connect()
    try:
        con.execute(
            f"COPY (SELECT * FROM read_csv_auto('{arquivo_csv.as_posix()}')) "
            f"TO '{arquivo_saida.as_posix()}' (FORMAT PARQUET)"
        )
    finally:
        con.close()

    sha = calcular_sha256(arquivo_saida)
    ignorado = _ja_processado(pasta_base, EstagioPipeline.CURATED, sha)
    manifesto = None
    if not ignorado:
        manifesto = _salvar_manifesto_estagio(
            pasta_base,
            EstagioPipeline.CURATED,
            sufixo,
            fonte="B3 COTAHIST",
            ativo="(múltiplos)",
            periodo_inicio="",
            periodo_fim="",
            arquivo=arquivo_saida,
            sha256=sha,
            registros=0,
            status="curado",
        )
    return ResultadoEstagio(
        estagio=EstagioPipeline.CURATED,
        arquivo=arquivo_saida,
        manifesto=manifesto,
        registros=0,
        sha256=sha,
        ignorado=ignorado,
    )


def executar_pipeline_cotahist(
    arquivo: Path,
    pasta_base: Path = Path("storage"),
    sufixo: str | None = None,
) -> ResultadoPipeline:
    """Executa o pipeline completo para um arquivo COTAHIST.

    Etapas: RAW → VALIDATED → NORMALIZED → CURATED (Parquet).
    """
    if sufixo is None:
        sufixo = arquivo.stem
    pipe = ResultadoPipeline(fonte=str(arquivo), tipo="cotahist")

    try:
        est_raw = _etapa_raw(pasta_base, arquivo, sufixo)
        pipe.estagios.append(est_raw)

        est_valid, registros = _etapa_validated_cotahist(pasta_base, arquivo, sufixo)
        pipe.estagios.append(est_valid)

        if not registros:
            pipe.erro = "Nenhum registro válido após validação"
            pipe.sucesso = False
            return pipe

        est_norm = _etapa_normalized_cotahist(pasta_base, registros, sufixo)
        pipe.estagios.append(est_norm)
        assert est_norm.arquivo is not None

        est_cur = _etapa_curated_parquet(pasta_base, est_norm.arquivo, sufixo)
        pipe.estagios.append(est_cur)

        pipe.sucesso = True
    except Exception as exc:  # noqa: BLE001
        pipe.erro = str(exc)
        pipe.sucesso = False

    return pipe


def executar_pipeline_sintetico(
    ticker: str,
    inicio: date,
    fim: date,
    pasta_base: Path = Path("storage"),
) -> ResultadoPipeline:
    """Executa o pipeline para dados sintéticos (testes técnicos).

    Etapas: RAW (CSV sintético) → NORMALIZED → CURATED (Parquet).
    """
    sufixo = f"{ticker}_{inicio.isoformat()}_{fim.isoformat()}"
    pipe = ResultadoPipeline(fonte=ticker, tipo="sintetico")

    try:
        # RAW: gera CSV sintético e armazena
        pasta_raw = _caminho_estagio(pasta_base, EstagioPipeline.RAW)
        pasta_raw.mkdir(parents=True, exist_ok=True)
        arquivo_raw = pasta_raw / f"{sufixo}_raw.csv"
        candles = gerar_candles_sinteticos(ticker, inicio, fim)
        exportar_csv_sintetico(candles, arquivo_raw)
        sha = calcular_sha256(arquivo_raw)
        ignorado = _ja_processado(pasta_base, EstagioPipeline.RAW, sha)
        if not ignorado:
            _salvar_manifesto_estagio(
                pasta_base,
                EstagioPipeline.RAW,
                sufixo,
                fonte="sintetico",
                ativo=ticker,
                periodo_inicio=inicio.isoformat(),
                periodo_fim=fim.isoformat(),
                arquivo=arquivo_raw,
                sha256=sha,
                registros=len(candles),
                status="raw",
            )
        pipe.estagios.append(
            ResultadoEstagio(
                estagio=EstagioPipeline.RAW,
                arquivo=arquivo_raw,
                manifesto=None,
                registros=len(candles),
                sha256=sha,
                ignorado=ignorado,
            )
        )

        # NORMALIZED (o CSV sintético já está normalizado)
        pasta_norm = _caminho_estagio(pasta_base, EstagioPipeline.NORMALIZED)
        pasta_norm.mkdir(parents=True, exist_ok=True)
        arquivo_norm = pasta_norm / f"{sufixo}_normalized.csv"
        shutil.copy2(arquivo_raw, arquivo_norm)
        sha = calcular_sha256(arquivo_norm)
        ignorado = _ja_processado(pasta_base, EstagioPipeline.NORMALIZED, sha)
        manifesto = None
        if not ignorado:
            manifesto = _salvar_manifesto_estagio(
                pasta_base,
                EstagioPipeline.NORMALIZED,
                sufixo,
                fonte="sintetico",
                ativo=ticker,
                periodo_inicio=inicio.isoformat(),
                periodo_fim=fim.isoformat(),
                arquivo=arquivo_norm,
                sha256=sha,
                registros=len(candles),
                status="normalizado",
            )
        pipe.estagios.append(
            ResultadoEstagio(
                estagio=EstagioPipeline.NORMALIZED,
                arquivo=arquivo_norm,
                manifesto=manifesto,
                registros=len(candles),
                sha256=sha,
                ignorado=ignorado,
            )
        )

        # CURATED (Parquet)
        est_cur = _etapa_curated_parquet(pasta_base, arquivo_norm, sufixo)
        pipe.estagios.append(est_cur)

        pipe.sucesso = True
    except Exception as exc:  # noqa: BLE001
        pipe.erro = str(exc)
        pipe.sucesso = False

    return pipe


def status_pipeline(pasta_base: Path = Path("storage")) -> dict[str, Any]:
    """Retorna o status de todos os estágios (arquivos e manifestos)."""
    status: dict[str, Any] = {}
    for estagio in EstagioPipeline:
        pasta = _caminho_estagio(pasta_base, estagio)
        manifestos: list[dict[str, Any]] = []
        if pasta.exists():
            for mpath in sorted(pasta.glob("*_manifesto.json")):
                try:
                    m = carregar_manifesto(mpath)
                    manifestos.append(m.to_dict())
                except Exception:
                    manifestos.append({"arquivo": str(mpath), "erro": "manifesto_invalido"})
        status[estagio.value] = {
            "pasta": str(pasta),
            "existe": pasta.exists(),
            "manifestos": manifestos,
            "total_manifestos": len(manifestos),
        }
    return status


def validar_manifesto(caminho: Path) -> dict[str, Any]:
    """Valida um manifesto: verifica SHA-256 do arquivo referenciado."""
    manifesto = carregar_manifesto(caminho)
    arquivo = Path(manifesto.arquivo)
    valido = False
    sha_atual = ""
    if arquivo.exists():
        sha_atual = calcular_sha256(arquivo)
        valido = sha_atual == manifesto.sha256
    return {
        "manifesto": str(caminho),
        "arquivo": manifesto.arquivo,
        "arquivo_existe": arquivo.exists(),
        "sha_manifesto": manifesto.sha256,
        "sha_atual": sha_atual,
        "valido": valido,
        "status": manifesto.status,
        "registros": manifesto.registros,
    }


__all__ = [
    "EstagioPipeline",
    "ResultadoEstagio",
    "ResultadoPipeline",
    "executar_pipeline_cotahist",
    "executar_pipeline_sintetico",
    "status_pipeline",
    "validar_manifesto",
]
