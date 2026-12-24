"""Fundamental Point-in-Time Engine (V7 / Fase 1 item 6).

Reaproveita `core.point_in_time.manager.PointInTimeManager` (STRICT: dados sem
procedência temporal vão para quarentena). Fornece as consultas do plano:

- obter_fundamentos_disponiveis(ativo, timestamp_simulacao)
- obter_demonstracao_vigente(empresa, timestamp_simulacao)
- obter_historico_point_in_time(ativo, indicador, timestamp_simulacao)

Regra: um registro só é acessível se data_referencia <= ts e
data_disponibilizacao <= ts (disponibilização operacional; >= publicação).
Divulgação posterior NÃO altera decisões passadas (testes adversariais).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Iterable, Sequence

from core.fundamental.models import Fundamento, VersaoDocumento, indicadores_aplicaveis
from core.point_in_time.manager import AcessoTemporal, PointInTimeManager, PoliticaTemporal


def _para_data(d) -> date | None:
    if d is None:
        return None
    if isinstance(d, datetime):
        return d.date()
    if isinstance(d, date):
        return d
    return None


@dataclass
class RegistroPIT:
    fundamento: Fundamento
    acesso: object  # ResultadoAcesso


class FundamentalPointInTimeStore:
    def __init__(self, politica: PoliticaTemporal = PoliticaTemporal.STRICT):
        self.politica = politica
        self._manager = PointInTimeManager(politica=politica)
        self._registros: list[Fundamento] = []
        self._quarentena: list[Fundamento] = []

    def registrar(self, *fundamentos: Fundamento) -> None:
        for f in fundamentos:
            self._registros.append(f)
        self._reavaliar_acessos()

    def _sem_procedencia(self, f: Fundamento) -> bool:
        return (_para_data(f.data_publicacao) is None
                and _para_data(f.data_disponibilizacao) is None)

    def _reavaliar_acessos(self) -> None:
        # quarentena: registros SEM qualquer procedência temporal (STRICT)
        self._quarentena = [f for f in self._registros if self._sem_procedencia(f)]

    def _acessivel_em(self, f: Fundamento, ts: date) -> bool:
        # avalia acesso em relação ao timestamp de simulação (ts)
        self._manager.definir_data_referencia(ts)
        res = self._manager.verificar_acesso_temporal(
            _para_data(f.data_referencia) or date(1900, 1, 1),
            _para_data(f.data_publicacao),
            _para_data(f.data_disponibilizacao),
        )
        return res.status == AcessoTemporal.PERMITIDO

    def obter_fundamentos_disponiveis(self, ativo: str, ts: date) -> list[Fundamento]:
        return [f for f in self._registros
                if f.ativo == ativo and self._acessivel_em(f, ts)]

    def obter_demonstracao_vigente(self, ativo: str, ts: date,
                                  conta: str | None = None) -> list[Fundamento]:
        """Vigente: o registro de maior data_referencia (e maior versão) disponível."""
        cands = [f for f in self.obter_fundamentos_disponiveis(ativo, ts)
                 if conta is None or f.conta == conta]
        if not cands:
            return []
        # mais recente por referência, depois versão
        return sorted(cands, key=lambda f: (f.data_referencia or date(1900, 1, 1),
                                           f.versao.versao))[-1:] and sorted(
            cands, key=lambda f: (f.data_referencia or date(1900, 1, 1), f.versao.versao))[-1:]

    def obter_historico_point_in_time(self, ativo: str, conta: str,
                                     ts: date) -> list[Fundamento]:
        """Histórico: todas as versões/reapresentações disponíveis até ts para a conta."""
        return [f for f in self.obter_fundamentos_disponiveis(ativo, ts)
                if f.conta == conta]

    def historico_completo(self, ativo: str) -> list[Fundamento]:
        return list(self._registros)

    def quarentena(self) -> list[Fundamento]:
        return [f for f in self._registros if self._sem_procedencia(f)]

    # --- Indicadores derivados (setor-aware) sobre o vigente ---
    def indicadores_em(self, ativo: str, ts: date) -> dict[str, float | None]:
        """Calcula indicadores a partir dos fundamentos disponíveis até ts.

        Retorna dict indicador -> valor (None se não aplicável/indisponível).
        Não inventa valores: conta ausente -> None.
        """
        fs = self.obter_fundamentos_disponiveis(ativo, ts)
        if not fs:
            return {}
        setor = next((f.setor for f in fs if f.setor), None)
        aplicaveis = indicadores_aplicaveis(setor)

        def _mais_recente(xs):
            return max(xs, key=lambda f: (f.data_referencia or date.min, f.versao.versao))

        def val(conta: str) -> float | None:
            xs = [f for f in fs if f.conta == conta and f.valor is not None]
            if not xs:
                return None
            return _mais_recente(xs).valor

        def serie(conta: str) -> list[tuple[date, float]]:
            xs = [(f.data_referencia, f.valor) for f in fs
                  if f.conta == conta and f.valor is not None and f.data_referencia]
            return sorted(set(xs))

        out: dict[str, float | None] = {}
        receita = val("receita_liquida")
        lucro = val("lucro_liquido")
        ativo_total = val("ativo_total")
        patrimonio = val("patrimonio_liquido")
        ebitda = val("ebitda")
        div_liq = val("divida_liquida")
        caixa_op = val("fluxo_caixa_operacional")
        capex = val("capex")

        if receita not in (None, 0) and lucro is not None:
            out["margem_liquida"] = lucro / receita
        if receita not in (None, 0) and ebitda is not None:
            out["margem_ebitda"] = ebitda / receita
        if patrimonio not in (None, 0) and lucro is not None:
            out["roe"] = lucro / patrimonio
        if ativo_total not in (None, 0) and lucro is not None:
            out["roa"] = lucro / ativo_total
        if div_liq is not None and ebitda not in (None, 0):
            out["divida_liquida_ebitda"] = div_liq / ebitda
        rec = serie("receita_liquida")
        if len(rec) >= 2 and rec[-2][1]:
            out["crescimento_receita"] = rec[-1][1] / rec[-2][1] - 1
        if caixa_op is not None and capex is not None:
            out["fcf"] = caixa_op - capex
        if receita not in (None, 0) and "fcf" in out and out["fcf"] is not None:
            out["fcf_yield"] = out["fcf"] / receita
        # mantém apenas aplicáveis ao setor (ou derivados universais)
        return {k: v for k, v in out.items()
                if k in aplicaveis or k in ("fcf", "fcf_yield")}
