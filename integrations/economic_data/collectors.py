"""Coletores de dados economicos (BCB/IBGE) a partir de arquivos LOCALES.

Nao baixa/rede sem autorizacao: le arquivos fornecidos pelo usuario (ex.:
series SGS do BCB, tabelas SIDRA do IBGE) e normaliza para um formato com
metadados (data referencia, origem, versao). Sem arquivo/valido -> BLOQUEADO
explicitamente (nao emula, nao usa sintetico).
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any


@dataclass
class ResultadoColetorEconomico:
    fonte: str
    arquivo: str
    encontrado: bool
    registros: list[dict[str, Any]] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)
    estado: str = "BLOQUEADO"


def _parse_data(valor: Any) -> date | None:
    if valor is None or str(valor).strip() == "":
        return None
    s = str(valor).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y%m"):
        try:
            if fmt == "%Y%m":
                return date(int(s[:4]), int(s[4:6]), 1)
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def coletar_bcb_sgs(arquivo: Path) -> ResultadoColetorEconomico:
    """Lê CSV do BCB SGS (series historicas) exportado localmente.

    Formato esperado: cabeçalho com codigo da serie e datas (AAAA-MM-DD ou AAAA/MM)
    e valores. Mapeia para registros {codigo_serie, data, valor}.
    """
    if not arquivo.exists():
        return ResultadoColetorEconomico("BCB/SGS", str(arquivo), False,
                                        erros=["Arquivo SGS nao encontrado; forneeca export."])
    try:
        texto = arquivo.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return ResultadoColetorEconomico("BCB/SGS", str(arquivo), True, erros=[str(exc)])

    linhas = list(csv.reader(texto.splitlines()))
    if not linhas:
        return ResultadoColetorEconomico("BCB/SGS", str(arquivo), True, erros=["Arquivo vazio."])
    header = [h.strip() for h in linhas[0]]
    # Detecta coluna de data (geralmente a ultima ou a 2a) e valor
    idx_data = next((i for i, h in enumerate(header) if "data" in h.lower() or i == len(header) - 1), None)
    if idx_data is None:
        idx_data = 1 if len(header) > 1 else 0
    registros = []
    erros = []
    for i, row in enumerate(linhas[1:], start=2):
        if len(row) <= idx_data:
            continue
        d = _parse_data(row[idx_data])
        if d is None:
            erros.append(f"linha {i}: data invalida")
            continue
        try:
            valor = float(str(row[-1]).replace(".", "").replace(",", ".")) if "," in str(row[-1]) else float(row[-1])
        except ValueError:
            try:
                valor = float(row[-1])
            except ValueError:
                erros.append(f"linha {i}: valor invalida")
                continue
        registros.append({"data": d.isoformat(), "valor": valor, "codigo_serie": header[0]})
    return ResultadoColetorEconomico(
        "BCB/SGS", str(arquivo), True, registros=registros, erros=erros,
        estado="IMPORTADO" if registros else "BLOQUEADO",
    )


def coletar_ibge_sidra(arquivo: Path) -> ResultadoColetorEconomico:
    """Lê CSV/tabela SIDRA do IBGE exportada localmente (tabela + variaveis).

    Suporta CSV com cabecalho; mapeia para {tabela, periodo, valor, variavel}.
    """
    if not arquivo.exists():
        return ResultadoColetorEconomico("IBGE/SIDRA", str(arquivo), False,
                                        erros=["Arquivo SIDRA nao encontrado; forneeca export."])
    try:
        texto = arquivo.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return ResultadoColetorEconomico("IBGE/SIDRA", str(arquivo), True, erros=[str(exc)])
    try:
        data = json.loads(texto)
        if isinstance(data, list):
            registros = [
                {"tabela": str(r.get("tabela", "")), "periodo": str(r.get("periodo", "")),
                 "valor": float(r.get("valor", 0)), "variavel": str(r.get("variavel", ""))}
                for r in data if isinstance(r, dict)
            ]
            return ResultadoColetorEconomico("IBGE/SIDRA", str(arquivo), True, registros=registros,
                                            estado="IMPORTADO" if registros else "BLOQUEADO")
    except json.JSONDecodeError:
        pass
    linhas = list(csv.reader(texto.splitlines()))
    if not linhas:
        return ResultadoColetorEconomico("IBGE/SIDRA", str(arquivo), True, erros=["Arquivo vazio."])
    registros = []
    erros = []
    for row in linhas[1:]:
        if len(row) < 3:
            continue
        try:
            valor = float(row[-1].replace(".", "").replace(",", "."))
        except ValueError:
            try:
                valor = float(row[-1])
            except ValueError:
                erros.append("valor invalido")
                continue
        registros.append({"tabela": row[0], "periodo": row[1], "valor": valor, "variavel": row[2] if len(row) > 2 else ""})
    return ResultadoColetorEconomico(
        "IBGE/SIDRA", str(arquivo), True, registros=registros, erros=erros,
        estado="IMPORTADO" if registros else "BLOQUEADO",
    )


__all__ = ["ResultadoColetorEconomico", "coletar_bcb_sgs", "coletar_ibge_sidra"]
