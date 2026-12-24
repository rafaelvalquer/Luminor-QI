"""Cliente de dados macroeconômicos (V7 / Fase 2) — BCB SGS via API.

Fonte oficial: https://api.bcb.gov.br/dados/serie/bcdata.sgs.<serie>/dados?formato=json

Observações de point-in-time:
- A API SGS retorna valores por data de referência, com o **valor mais recente**
  disponível (sem histórico de vintages). Portanto, para homologações que
  dependam de "o que era conhecido na data", registra-se a limitação: a série é
  tratada como *revisada/atual* e NÃO deve ser usada em validação PIT estrita
  sem um histórico de vintages. Para uso exploratório/regime, usa-se a série
  com data de referência.
- Séries utilizadas: 11=Selic diária, 12=CDI diário, 432=Meta Selic (% a.a.,
  mensal), 433=IPCA mensal, 189=IGP-M mensal, 7478=IPCA-15 mensal. Confirmar
  antes de cada campanha (ver SGS_AUDIT.md). A série 7 (Ibovespa) NÃO está na
  API SGS (404) e deve vir de fonte dedicada (B3).

Este módulo não contorna restrições e não inventa dados; falha explícita se a
requisição falhar.
"""
from __future__ import annotations

import json
import os
import urllib.request
from datetime import date, datetime
from typing import Iterable

CACHE_DIR = os.path.join("data", "macro", "bcb_sgs")

# serie SGS -> (nome oficial, unidade, frequencia)
# Identificacao confirmada na documentacao BCB e por verificacao de dados
# (ver reports/research/v7/financial/SGS_AUDIT.md).
# ATENCAO: 432 = Meta Selic (% a.a., NAO e CDI e NAO e taxa efetiva diaria).
#          CDI diario e 12. Selic efetiva diaria e 11.
SERIES = {
    11: ("Selic diaria", "% a.a.", "diaria"),
    12: ("CDI diario", "% a.a.", "diaria"),
    432: ("Meta Selic", "% a.a.", "mensal"),
    433: ("IPCA mensal", "%", "mensal"),
    189: ("IGP-M mensal", "%", "mensal"),
    7478: ("IPCA-15 mensal", "%", "mensal"),
}


def _url(serie: int, ano_ini: int, ano_fim: int) -> str:
    return (f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
            f"?formato=json&dataInicial=01/01/{ano_ini}&dataFinal=31/12/{ano_fim}")


def _parse_data(s: str) -> date:
    return datetime.strptime(s, "%d/%m/%Y").date()


def _fetch_range(serie: int, ano_ini: int, ano_fim: int) -> list[tuple[date, float]]:
    """Busca por ano (chunk) e concatena; evita limites/teto da API SGS."""
    out: list[tuple[date, float]] = []
    for ano in range(ano_ini, ano_fim + 1):
        cache = os.path.join(CACHE_DIR, f"sgs_{serie}_{ano}.json")
        if os.path.exists(cache):
            with open(cache, encoding="utf-8") as f:
                raw = json.load(f)
        else:
            req = urllib.request.Request(_url(serie, ano, ano),
                                        headers={"User-Agent": "Luminor-QI/V7",
                                                 "Accept": "application/json, text/plain, */*"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    raw = json.loads(r.read().decode("utf-8"))
            except Exception as exc:
                raise RuntimeError(f"falha ao buscar SGS {serie}/{ano}: {exc}") from exc
            with open(cache, "w", encoding="utf-8") as f:
                json.dump(raw, f, ensure_ascii=False)
        for item in raw:
            try:
                out.append((_parse_data(item["data"]), float(item["valor"])))
            except (KeyError, ValueError):
                continue
    return sorted(out)


def fetch_sgs(serie: int, ano_ini: int, ano_fim: int, *, usar_cache: bool = True) -> list[tuple[date, float]]:
    """Retorna lista de (data_referencia, valor). Lança RuntimeError em falha."""
    if not usar_cache:
        return _fetch_range(serie, ano_ini, ano_fim)
    # cache por ano já é usado em _fetch_range; mantém assinatura compatível
    return _fetch_range(serie, ano_ini, ano_fim)


def series_disponiveis() -> dict[int, tuple[str, str, str]]:
    return dict(SERIES)


def limiacao_vintages() -> str:
    return ("SGS: sem histórico de vintages; valores são os mais recentes por data "
            "de referência. Excluir de homologações PIT estritas que dependam do "
            "valor conhecido na data; usar em regime/exploração com essa ressalva.")
