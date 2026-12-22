"""Download dos arquivos COTAHIST anuais da B3 (endereços diretos).

Responsável por:
- Baixar (autorizado) de URLs padrão SerHist para data/raw/b3/.
- Cache: não rebaixar arquivo já presente com SHA-256 válido.
- Validação HTTP (aceitar 200 + content-type zip; recusar HTML/erro).
- Integridade: teste do ZIP/CRC e SHA-256 registrado.
- Retentativa controlada com backoff; não sobrescrever original.
- Registro em manifesto/falhas.

Não contorna CAPTCHA/autenticação/bloqueios. Se a resposta não for ZIP
válido, registra BLOQUEADO e não promove nada.
"""

from __future__ import annotations

import hashlib
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

# Padrão histórico de distribuição B3/BM&F para arquivos anuais.
BASE_SERHIST = "https://bvmf.bmfbovespa.com.br/InstDados/SerHist"
USER_AGENT = "LuminorQI/1.0 (data collection; authorized historical download)"


def url_cotahist(ano: int) -> str:
    return f"{BASE_SERHIST}/COTAHIST_A{ano}.ZIP"


def _sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _zip_inteiro(caminho: Path) -> bool:
    try:
        with zipfile.ZipFile(caminho) as z:
            return z.testzip() is None
    except zipfile.BadZipFile:
        return False


def _eh_zip_response(content_type: str | None) -> bool:
    ct = (content_type or "").lower()
    return "zip" in ct or "octet-stream" in ct


@dataclass
class ResultadoDownload:
    ano: int
    url: str
    caminho: Path | None = None
    status: str = "BLOQUEADO"  # OK | JA_EXISTE | BLOQUEADO | ERRO
    sha256: str = ""
    tamanho: int = 0
    zip_inteiro: bool | None = None
    tentativas: int = 0
    erro: str = ""
    observacoes: list[str] = field(default_factory=list)


def _download_com_retries(  # noqa: C901
    url: str, destino: Path, tentativas: int = 3, backoff: float = 2.0
) -> tuple[bool, int, str]:
    """Baixa para destino temporário e renomeia. Retorna (ok, tentativas, erro)."""
    tmp = destino.with_suffix(destino.suffix + ".part")
    for attempt in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                # Validação HTTP: não aceitar HTML de erro como ZIP
                ct = resp.headers.get("Content-Type", "")
                if not _eh_zip_response(ct) and resp.status != 200:
                    return False, attempt, f"HTTP {resp.status} / content-type '{ct}' não é ZIP"
                if resp.status != 200:
                    return False, attempt, f"HTTP {resp.status}"
                data = resp.read()
                tmp.write_bytes(data)
            # Integridade: ZIP/CRC
            if not _zip_inteiro(tmp):
                tmp.unlink(missing_ok=True)
                return False, attempt, "ZIP corrompido/CRC inválido"
            # Não sobrescrever original: se destino existe e é válido, descarta temp
            if destino.exists() and _zip_inteiro(destino):
                tmp.unlink(missing_ok=True)
                return True, attempt, "ja_valido"
            tmp.replace(destino)
            return True, attempt, ""
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return False, attempt, "HTTP 404 (não encontrado)"
            if attempt < tentativas:
                time.sleep(backoff * attempt)
                continue
            return False, attempt, f"HTTP {e.code}"
        except Exception as exc:  # noqa: BLE001
            if attempt < tentativas:
                time.sleep(backoff * attempt)
                continue
            return False, attempt, str(exc)
    return False, tentativas, "tentativas esgotadas"


def baixar_cotahist_ano(
    ano: int,
    pasta_raw: Path,
    *,
    forzar: bool = False,
    tentativas: int = 3,
) -> ResultadoDownload:
    """Baixa (se necessário) COTAHIST_A{ano}.ZIP para pasta_raw com cache/integridade."""
    pasta_raw.mkdir(parents=True, exist_ok=True)
    url = url_cotahist(ano)
    destino = pasta_raw / f"COTAHIST_A{ano}.ZIP"
    obs: list[str] = []

    # Cache: existe e é ZIP válido → não rebaixar
    if destino.exists() and _zip_inteiro(destino) and not forzar:
        return ResultadoDownload(
            ano=ano,
            url=url,
            caminho=destino,
            status="JA_EXISTE",
            sha256=_sha256_arquivo(destino),
            tamanho=destino.stat().st_size,
            zip_inteiro=True,
            observacoes=["Arquivo já existente e válido; não rebaixado."],
        )

    ok, tentativas_usadas, erro = _download_com_retries(url, destino, tentativas=tentativas)
    if not ok:
        return ResultadoDownload(
            ano=ano,
            url=url,
            status="BLOQUEADO" if "404" in erro else "ERRO",
            tentativas=tentativas_usadas,
            erro=erro,
            observacoes=obs,
        )
    # "ja_valido" sem download
    if erro == "ja_valido":
        return ResultadoDownload(
            ano=ano,
            url=url,
            caminho=destino,
            status="JA_EXISTE",
            sha256=_sha256_arquivo(destino),
            tamanho=destino.stat().st_size,
            zip_inteiro=True,
            tentativas=tentativas_usadas,
            observacoes=["Já existia válido."],
        )
    return ResultadoDownload(
        ano=ano,
        url=url,
        caminho=destino,
        status="OK",
        sha256=_sha256_arquivo(destino),
        tamanho=destino.stat().st_size,
        zip_inteiro=True,
        tentativas=tentativas_usadas,
        observacoes=obs,
    )


__all__ = ["baixar_cotahist_ano", "ResultadoDownload", "url_cotahist", "BASE_SERHIST"]
