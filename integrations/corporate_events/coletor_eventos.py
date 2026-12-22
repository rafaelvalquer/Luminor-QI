"""Coletor de eventos corporativos a partir de arquivo LEGITIMO fornecido.

Recebe um CSV/JSON com eventos (dividendos/JCP/desdobramento/grupamento/
bonificacao) fornecido pelo usuario apos acesso autorizado (ex.: exportacao CVM
ou fonte interna). NAO gera dados sinteticos: sem arquivo valido -> BLOQUEADO
com erro explicito.

Colunas obrigatorias (nomes aceitos com alias):
  ticker, tipo, data_ex (ou data_exercicio), [valor_por_acao], [fator_ajuste],
  [data_divulgacao], [versao], [id_evento].

Valida: data_ex parseavel, tipo conhecido, ticker nao vazio; eventos retificados
carregam versao. Retorna Eventos (core.corporate_actions.Evento) para o pipeline.
"""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

from core.corporate_actions.proventos import Evento

TIPOS_VALIDOS = {"dividend", "jcp", "split", "desdobramento", "grupamento", "bonificacao"}

_ALIASES = {
    "ticker": {"ticker", "codneg", "ativo"},
    "tipo": {"tipo", "tipo_evento", "operacao"},
    "data_ex": {"data_ex", "data_exercicio", "ex_date"},
    "valor_por_acao": {"valor_por_acao", "valor", "provento", "value"},
    "fator_ajuste": {"fator_ajuste", "fator", "factor"},
    "data_divulgacao": {"data_divulgacao", "divulgacao", "disponibilizacao"},
    "versao": {"versao", "version"},
    "id_evento": {"id_evento", "id", "event_id"},
}


@dataclass
class ResultadoColetoresEventos:
    arquivo: str
    encontrado: bool
    eventos: list[Evento] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)
    estado: str = "BLOQUEADO"  # IMPORTADO | BLOQUEADO
    observacoes: list[str] = field(default_factory=list)


def _parse_data(valor: Any) -> date | None:
    if valor is None or str(valor).strip() == "":
        return None
    s = str(valor).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s[:19], fmt).date() if "T" in fmt else datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    try:
        return date.fromisoformat(s[:10])
    except ValueError:
        return None


def _normalizar_cabecalho(campo: str) -> str:
    return (campo or "").strip().lower()


def _mapear_linha(linha: dict[str, str]) -> dict[str, str]:
    out: dict[str, str] = {}
    norm = {_normalizar_cabecalho(k): v for k, v in linha.items() if k is not None}
    for campo, aliases in _ALIASES.items():
        for a in aliases:
            if a in norm:
                out[campo] = norm[a]
                break
    return out


def _para_evento(mapa: dict[str, str], lineno: int) -> Evento | None:
    ticker = (mapa.get("ticker") or "").strip()
    tipo = (mapa.get("tipo") or "").strip().lower()
    data_ex = _parse_data(mapa.get("data_ex"))
    if not ticker or not tipo or data_ex is None:
        return None
    if tipo not in TIPOS_VALIDOS:
        return None
    try:
        valor = float(mapa.get("valor_por_acao") or 0.0)
    except ValueError:
        valor = 0.0
    try:
        fator = float(mapa.get("fator_ajuste") or 1.0)
    except ValueError:
        fator = 1.0
    versao = 1
    try:
        versao = int(float(mapa.get("versao") or 1))
    except ValueError:
        versao = 1
    id_evento = (mapa.get("id_evento") or "").strip() or None
    disp = _parse_data(mapa.get("data_divulgacao"))
    return Evento(
        ticker=ticker,
        tipo=tipo,
        data_ex=data_ex,
        data_disponibilizacao=disp,
        valor_por_acao=valor,
        fator_ajuste=fator,
        versao=versao,
        id_evento=id_evento,
    )


def coletar_eventos_de_arquivo(caminho: Path) -> ResultadoColetoresEventos:  # noqa: C901
    """Importa eventos de CSV/JSON legitimo. Sem arquivo/valido -> BLOQUEADO."""
    if not caminho.exists():
        return ResultadoColetoresEventos(
            arquivo=str(caminho), encontrado=False,
            erros=["Arquivo nao encontrado; forneeca export legitima de eventos."],
        )
    try:
        texto = caminho.read_text(encoding="utf-8")
    except OSError as exc:
        return ResultadoColetoresEventos(
            arquivo=str(caminho), encontrado=True, erros=[f"Falha de leitura: {exc}"],
        )

    eventos: list[Evento] = []
    erros: list[str] = []
    if caminho.suffix.lower() == ".json":
        try:
            data = json.loads(texto)
        except json.JSONDecodeError as exc:
            return ResultadoColetoresEventos(
                arquivo=str(caminho), encontrado=True, erros=[f"JSON invalido: {exc}"],
            )
        itens = data if isinstance(data, list) else data.get("eventos", [])
        for item in itens:
            if isinstance(item, dict):
                ev = _para_evento(_mapear_linha({str(k): str(v) for k, v in item.items()}), 0)
                if ev is None:
                    erros.append("Linha/objeto invalido ignorado.")
                else:
                    eventos.append(ev)
    else:
        reader = csv.DictReader(texto.splitlines())
        for i, linha in enumerate(reader, start=2):
            ev = _para_evento(_mapear_linha(linha), i)
            if ev is None:
                erros.append(f"Linha {i} invalida ignorada.")
            else:
                eventos.append(ev)

    if not eventos and not erros:
        erros.append("Nenhum evento valido no arquivo.")
    return ResultadoColetoresEventos(
        arquivo=str(caminho),
        encontrado=True,
        eventos=eventos,
        erros=erros,
        estado="IMPORTADO" if eventos else "BLOQUEADO",
        observacoes=[f"eventos={len(eventos)} erros={len(erros)}"],
    )


__all__ = ["ResultadoColetoresEventos", "coletar_eventos_de_arquivo", "TIPOS_VALIDOS"]
