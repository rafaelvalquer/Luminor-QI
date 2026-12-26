"""Download dos arquivos DFP/ITR da CVM (dados abertos)."""
from __future__ import annotations

import hashlib
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BASE_CVM = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC"
USER_AGENT = "LuminorQI/1.0 (data collection; authorized CVM open data)"


def url_cvm_df(ano: int, tipo: str = "DFP") -> str:
    """URL para DFP ou ITR de um ano."""
    tipo_upper = tipo.upper()
    pasta = "DFP" if tipo_upper == "DFP" else "ITR"
    return f"{BASE_CVM}/{pasta}/DADOS/{pasta.lower()}_cia_aberta_{ano}.zip"


def _sha256_arquivo(caminho: Path) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_com_retries(url: str, destino: Path, tentativas: int = 3, backoff: float = 2.0) -> tuple[bool, int, str]:
    """Baixa para destino temporário e renomeia."""
    tmp = destino.with_suffix(destino.suffix + ".part")
    for attempt in range(1, tentativas + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=120) as resp:
                ct = resp.headers.get("Content-Type", "")
                if resp.status != 200:
                    return False, attempt, f"HTTP {resp.status}"
                data = resp.read()
                tmp.write_bytes(data)
            if not zipfile.is_zipfile(tmp):
                tmp.unlink(missing_ok=True)
                return False, attempt, "Não é ZIP válido"
            if destino.exists() and zipfile.is_zipfile(destino):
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
        except Exception as exc:
            if attempt < tentativas:
                time.sleep(backoff * attempt)
                continue
            return False, attempt, str(exc)
    return False, tentativas, "tentativas esgotadas"


@dataclass
class ResultadoDownloadCVM:
    ano: int
    tipo: str
    url: str
    caminho: Path | None = None
    status: str = "BLOQUEADO"
    sha256: str = ""
    tamanho: int = 0
    erro: str = ""


def baixar_cvm_ano(ano: int, pasta_raw: Path, tipo: str = "DFP") -> ResultadoDownloadCVM:
    """Baixa (se necessário) DFP/ITR zip para pasta_raw."""
    pasta_raw.mkdir(parents=True, exist_ok=True)
    url = url_cvm_df(ano, tipo)
    destino = pasta_raw / f"{tipo.lower()}_cia_aberta_{ano}.zip"
    res = ResultadoDownloadCVM(ano=ano, tipo=tipo, url=url)

    if destino.exists() and zipfile.is_zipfile(destino):
        res.caminho = destino
        res.status = "JA_EXISTE"
        res.sha256 = _sha256_arquivo(destino)
        res.tamanho = destino.stat().st_size
        return res

    ok, tent, erro = _download_com_retries(url, destino)
    if ok:
        res.status = "OK"
        res.caminho = destino
        res.sha256 = _sha256_arquivo(destino)
        res.tamanho = destino.stat().st_size
    else:
        res.status = "BLOQUEADO" if erro.startswith("HTTP 404") else "ERRO"
        res.erro = erro
    return res