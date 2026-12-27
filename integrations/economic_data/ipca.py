"""Download de inflacao (IPCA - SGS 433) do BCB para periodos historicos.

SGS 433 = IPCA variacao mensal. Para 1986-1994, a serie SGS 433 cobre
medias mensais (depois de 1994 passa a ser 433 com mais frequencia).
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

SGS_IPCA_SERIE = 433
BCB_API = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
USER_AGENT = "LuminorQI/1.0 (inflation data; authorized BCB open data)"


def _url_sgs(serie: int, ini: date, fim: date) -> str:
    return BCB_API.format(serie=serie) + (
        f"?formato=json&dataInicial={ini.day:02d}/{ini.month:02d}/{ini.year}"
        f"&dataFinal={fim.day:02d}/{fim.month:02d}/{fim.year}"
    )


@dataclass
class ResultadoInflacao:
    serie: int
    ini: date
    fim: date
    registros: list[dict[str, Any]] = field(default_factory=list)
    estado: str = "ERRO"
    erro: str = ""


def _parse_data(valor: str) -> date | None:
    """Parse data DD/MM/YYYY."""
    try:
        d, m, y = valor.strip().split("/")
        return date(int(y), int(m), int(d))
    except (ValueError, AttributeError):
        return None


def baixar_inflacao_ipca(ini: date, fim: date, salvar: Path | None = None) -> ResultadoInflacao:
    """Baixa IPCA mensal (SGS 433) do BCB."""
    url = _url_sgs(SGS_IPCA_SERIE, ini, fim)
    res = ResultadoInflacao(serie=SGS_IPCA_SERIE, ini=ini, fim=fim)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for item in data:
            d = _parse_data(item.get("data", ""))
            if d is None:
                continue
            try:
                valor = float(item.get("valor", "0").replace(",", "."))
            except ValueError:
                valor = 0.0
            res.registros.append({"data": d.isoformat(), "valor": valor, "serie": SGS_IPCA_SERIE})
        res.estado = "IMPORTADO" if res.registros else "BLOQUEADO"
    except urllib.error.HTTPError as e:
        res.estado = "BLOQUEADO"
        res.erro = f"HTTP {e.code}"
    except Exception as e:
        res.estado = "ERRO"
        res.erro = str(e)

    if salvar and res.registros:
        salvar.parent.mkdir(parents=True, exist_ok=True)
        with open(salvar, "w", encoding="utf-8") as f:
            json.dump({"serie": SGS_IPCA_SERIE, "ini": ini.isoformat(), "fim": fim.isoformat(),
                       "registros": res.registros}, f, indent=2, default=str)
    return res


def inflacao_acumulada(ini: date, fim: date, salvar: Path | None = None) -> tuple[float, int]:
    """Retorna inflacao acumulada (composicao mensal) e n de meses."""
    res = baixar_inflacao_ipca(ini, fim, salvar)
    if res.estado != "IMPORTADO":
        return float("nan"), 0
    # IPCA SGS 433 e variacao mensal; capitaliza mensalmente
    registros = sorted(res.registros, key=lambda x: x["data"])
    if not registros:
        return float("nan"), 0
    fator = 1.0
    for r in registros:
        fator *= (1.0 + r["valor"] / 100.0)
    return fator - 1.0, len(registros)
