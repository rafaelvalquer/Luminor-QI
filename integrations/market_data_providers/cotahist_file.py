"""Coletor de arquivo COTAHIST (B3) a partir de arquivo legítimo fornecido.

Recebe um ZIP/TXT de COTAHIST oficial (arquivo local fornecido pelo usuário
após acesso autorizado) e o importa usando o parser já validado
(integrations.data_ingestion.cotahist), com:
  - verificação de integridade do ZIP (membros legíveis)
  - verificação de tamanho/encoding (latin-1 no layout oficial)
  - checksum SHA-256 do arquivo de entrada
  - versionamento e manifesto
  - falha explícita (sem emular) quando não há arquivo/integridade

Este módulo NÃO gera dados sintéticos. Sem arquivo real fornecido, não há
coleta (retorna vazio/falha).
"""

from __future__ import annotations

import hashlib
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from integrations.data_ingestion.cotahist import importar_cotahist, parse_cotahist_stream


def sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _zip_inteiro(caminho: Path) -> tuple[bool, list[str]]:
    """Verifica integridade do ZIP (CRC) e lista membros de dados (não diretórios).

    Aceita membros com ou sem extensão (ex.: COTAHIST.A2000) e ignore
    diretórios (terminam em '/').
    """
    try:
        with zipfile.ZipFile(caminho) as z:
            bad = z.testzip()
            membros = [n for n in z.namelist() if not n.endswith("/")]
            return (bad is None), membros
    except zipfile.BadZipFile:
        return False, []


@dataclass
class ResultadoColetaCotahist:
    """Resultado da coleta/importação de um arquivo COTAHIST."""

    arquivo: str
    sha256: str
    encontrado: bool
    zip_inteiro: bool | None
    membros_zip: list[str] = field(default_factory=list)
    registros: int = 0
    quarentena: int = 0
    erros: list[str] = field(default_factory=list)
    manifesto: str | None = None
    estado: str = "BLOQUEADO"  # COLETADO | IMPORTADO | VALIDADO | HOMOLOGADO | BLOQUEADO
    observacoes: list[str] = field(default_factory=list)


def coletar_cotahist(
    arquivo_zip: Path,
    pasta_saida: Path,
    origem_licenca: str = "B3 COTAHIST (arquivo local fornecido)",
    validar_ohlc: bool = True,
) -> ResultadoColetaCotahist:
    """Importa um arquivo COTAHIST legítimo (ZIP/TXT) via parser/importador.

    NÃO cria dados sintéticos. Se o arquivo não existir ou o ZIP estiver
    corrompido, retorna estado BLOQUEADO com erro explícito.
    """
    if not arquivo_zip.exists():
        return ResultadoColetaCotahist(
            arquivo=str(arquivo_zip),
            sha256="",
            encontrado=False,
            zip_inteiro=None,
            estado="BLOQUEADO",
            observacoes=["Arquivo COTAHIST não encontrado; forneça o arquivo legítimo."],
        )

    sha = sha256_arquivo(arquivo_zip)
    zip_inteiro: bool | None = None
    membros: list[str] = []
    if arquivo_zip.suffix.lower() == ".zip":
        zip_inteiro, membros = _zip_inteiro(arquivo_zip)
        if not zip_inteiro:
            return ResultadoColetaCotahist(
                arquivo=str(arquivo_zip),
                sha256=sha,
                encontrado=True,
                zip_inteiro=False,
                membros_zip=membros,
                estado="BLOQUEADO",
                observacoes=["ZIP corrompido/CRC inválido; não importar."],
            )
        # Prefere o primeiro membro de dados (pode ser sem extensão, ex.: COTAHIST.A2000)
        if membros:
            import zipfile as _zf

            with _zf.ZipFile(arquivo_zip) as z:
                txt = membros[0]
                destino = pasta_saida / f"_tmp_{Path(txt).name}"
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_bytes(z.read(txt))
                alvo = destino
        else:
            return ResultadoColetaCotahist(
                arquivo=str(arquivo_zip),
                sha256=sha,
                encontrado=True,
                zip_inteiro=True,
                membros_zip=membros,
                estado="BLOQUEADO",
                observacoes=["ZIP sem membros de dados; não importar."],
            )
    else:
        alvo = arquivo_zip

    # Parse e validação
    try:
        resultado = parse_cotahist_stream(alvo, validar_ohlc=validar_ohlc)
    except Exception as exc:  # noqa: BLE001
        return ResultadoColetaCotahist(
            arquivo=str(arquivo_zip),
            sha256=sha,
            encontrado=True,
            zip_inteiro=zip_inteiro,
            membros_zip=membros,
            estado="BLOQUEADO",
            observacoes=[f"Falha ao parsear: {exc}"],
        )

    if not resultado.registros:
        return ResultadoColetaCotahist(
            arquivo=str(arquivo_zip),
            sha256=sha,
            encontrado=True,
            zip_inteiro=zip_inteiro,
            membros_zip=membros,
            registros=0,
            quarentena=len(resultado.quarentena),
            erros=resultado.erros[:10],
            estado="BLOQUEADO",
            observacoes=["Nenhum registro válido após validação; ver arquivo/quarentena."],
        )

    # Importa (persiste CSV normalizado + manifesto) reaproveitando o importador
    try:
        manifesto = importar_cotahist(
            alvo, pasta_saida, origem_licenca=origem_licenca, validar_ohlc=validar_ohlc
        )
    except Exception as exc:  # noqa: BLE001
        return ResultadoColetaCotahist(
            arquivo=str(arquivo_zip),
            sha256=sha,
            encontrado=True,
            zip_inteiro=zip_inteiro,
            membros_zip=membros,
            registros=len(resultado.registros),
            quarentena=len(resultado.quarantena)
            if hasattr(resultado, "quarantena")
            else len(resultado.quarentena),
            erros=[str(exc)],
            estado="BLOQUEADO",
            observacoes=["Falha na persistência/importação."],
        )

    estado = "IMPORTADO"
    if not resultado.erros and not resultado.quarentena:
        estado = "VALIDADO"
    return ResultadoColetaCotahist(
        arquivo=str(arquivo_zip),
        sha256=sha,
        encontrado=True,
        zip_inteiro=zip_inteiro,
        membros_zip=membros,
        registros=len(resultado.registros),
        quarentena=len(resultado.quarentena),
        erros=resultado.erros[:10],
        manifesto=str(manifesto.arquivo) if manifesto else None,
        estado=estado,
        observacoes=[
            f"contagem_trailer={resultado.total_declarado}",
            f"quarentena={len(resultado.quarentena)}",
        ],
    )


__all__ = ["coletar_cotahist", "ResultadoColetaCotahist", "sha256_arquivo"]
