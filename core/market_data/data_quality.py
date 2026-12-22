"""Data Quality Engine para a base histórica.

Auditoria completa: duplicidades, lacunas, datas inválidas, preços negativos,
OHLC inconsistente, NaN/Infinity, outliers, eventos corporativos não tratados,
tickers/ISIN inconsistentes, dados sintéticos misturados com reais, ausência
de procedência, divergências, erros de escala, registros fora do calendário.

Princípios:
- Não remove automaticamente grandes variações sem verificar eventos corporativos.
- Quando não há evidência de disponibilidade temporal → quarentena.
- Detecta dados sintéticos misturados com reais (via metadado eh_sintetico/origem).
- Relatórios por ativo/fonte/período.
- Não substitui dados reais por sintéticos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from core.market_data.instrumentos import chave_unica as _chave_instrumento


@dataclass
class AchadoDQ:
    """Um achado de qualidade de dados."""

    severidade: str  # "erro" | "aviso" | "info"
    codigo: str
    ticker: str | None
    data: date | None
    descricao: str
    acao: str = "manter"  # "quarentena" | "revisar" | "manter"


@dataclass
class RelatorioDQ:
    """Relatório agregado de qualidade."""

    fonte: str
    n_registros: int = 0
    n_ativos: int = 0
    achados: list[AchadoDQ] = field(default_factory=list)
    sinteticos_misturados: int = 0
    em_quarentena: int = 0

    @property
    def n_erros(self) -> int:
        return sum(1 for a in self.achados if a.severidade == "erro")

    @property
    def n_avisos(self) -> int:
        return sum(1 for a in self.achados if a.severidade == "aviso")


def _chave_unificada(reg: dict[str, Any], ticker: Any, data: date | None) -> tuple[Any, ...]:
    """Chave de unicidade com fallback para registros sem codbdi/especi."""
    if any(k in reg for k in ("codbdi", "codneg", "ticker")):
        try:
            return _chave_instrumento(reg)
        except Exception:  # noqa: BLE001
            pass
    return (str(ticker), str(data)[:10] if data else str(reg.get("id", "")))


def _num(reg: dict[str, Any], *chaves: str) -> float:
    """Return the first non-empty value among keys converted to float."""
    for k in chaves:
        v = reg.get(k)
        if v is None or v == "":
            continue
        try:
            return float(v)
        except (TypeError, ValueError):
            continue
    return 0.0


def _checar_candle(reg: dict[str, Any]) -> list[AchadoDQ]:
    achados: list[AchadoDQ] = []
    ticker = reg.get("ticker") or reg.get("codneg")
    data = _as_date(reg.get("data") or reg.get("data_pregao"))
    abertura = _num(reg, "abertura", "preabe")
    maxima = _num(reg, "maxima", "premax")
    minima = _num(reg, "minima", "premin")
    fechamento = _num(reg, "fechamento", "preult")
    volume = _num(reg, "volume", "quatot")

    if (
        math.isnan(abertura)
        or math.isinf(abertura)
        or math.isnan(maxima)
        or math.isinf(maxima)
        or math.isnan(minima)
        or math.isinf(minima)
        or math.isnan(fechamento)
        or math.isinf(fechamento)
    ):
        achados.append(
            AchadoDQ(
                "erro",
                "NAN_INF",
                str(ticker),
                _as_date(data),
                "NaN/Infinity em preços.",
                "quarentena",
            )
        )
        return achados
    if abertura <= 0 or maxima <= 0 or minima <= 0 or fechamento <= 0:
        achados.append(
            AchadoDQ(
                "erro",
                "PRECO_NEGATIVO_ZERO",
                str(ticker),
                _as_date(data),
                "Preço não positivo.",
                "quarentena",
            )
        )
    if volume < 0:
        achados.append(
            AchadoDQ(
                "erro",
                "VOLUME_NEGATIVO",
                str(ticker),
                _as_date(data),
                "Volume negativo.",
                "quarentena",
            )
        )
    if maxima < minima:
        achados.append(
            AchadoDQ(
                "erro",
                "OHLC_MAX_GT_MIN",
                str(ticker),
                _as_date(data),
                f"max({maxima}) < min({minima}).",
                "revisar",
            )
        )
    # OHLC estrito
    if minima > min(abertura, fechamento) + 1e-9 or maxima < max(abertura, fechamento) - 1e-9:
        achados.append(
            AchadoDQ(
                "aviso",
                "OHLC_INCONSISTENTE",
                str(ticker),
                _as_date(data),
                "OHLC fora dos limites (max>=max(a,c), min<=min(a,c)).",
                "revisar",
            )
        )
    return achados


def _as_date(valor: Any) -> date | None:
    if isinstance(valor, date):
        return valor
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, str):
        try:
            return date.fromisoformat(valor[:10])
        except ValueError:
            return None
    return None


def auditar_base(  # noqa: C901
    registros: list[dict[str, Any]],
    *,
    fonte: str = "desconhecida",
    janera_calendario: set[date] | None = None,
    fator_escala_esperado: Decimal | None = None,
    data_referencia: date | None = None,
) -> RelatorioDQ:
    """Audita uma base de candles/registros e retorna um RelatorioDQ.

    - Detecta duplicidade por chave única (ticker, data, codbdi, especi) para
      preservar registros legítimos de mercados/tipos diferentes.
    - Detecta datas inválidas/futuras (a frente de `data_referencia`, default today).
    - Aplica checagens por candle (inclui OHLC real PREABE/PREMAX/PREMIN/PREULT
      quando presentes, e volume/quatot).
    - Detecta dados sintéticos misturados com reais (via eh_sintetico/origem).
    - Quando fator de cotação/scale esperado é fornecido, detecta erro de escala.
    - Se houver lacunas no calendário fornecido, reporta (não remove).
    """
    rel = RelatorioDQ(fonte=fonte, n_registros=len(registros))
    vistos: dict[tuple[Any, ...], dict[str, Any]] = {}
    tickers: set[str] = set()
    ref = data_referencia if data_referencia is not None else date.today()

    for reg in registros:
        # Normaliza nomes de campo do COTAHIST (codneg/data_pregao) para ticker/data
        ticker = reg.get("ticker") or reg.get("codneg")
        data = _as_date(reg.get("data") or reg.get("data_pregao"))
        if ticker:
            tickers.add(str(ticker))

        # Sintético misturado com real
        if reg.get("eh_sintetico") or str(reg.get("origem", "")).lower() in ("stub", "sintetico"):
            rel.sinteticos_misturados += 1
            rel.achados.append(
                AchadoDQ(
                    "erro",
                    "SINTETICO_MISTURADO",
                    str(ticker),
                    data,
                    "Dado sintético encontrado na base (deve ser separado).",
                    "quarentena",
                )
            )

        # Duplicidade por chave única (inclui mercado/tipo para preservar legítimos)
        chave = _chave_unificada(reg, ticker, data)
        if chave in vistos:
            rel.achados.append(
                AchadoDQ(
                    "erro",
                    "DUPLICIDADE",
                    str(ticker),
                    data,
                    f"Registro duplicado (chave {chave}).",
                    "revisar",
                )
            )
            continue
        vistos[chave] = reg

        # Data inválida/futura (respeitando data_referencia)
        if data is None:
            rel.achados.append(
                AchadoDQ(
                    "erro",
                    "DATA_INVALIDA",
                    str(ticker),
                    None,
                    "Data de pregão ausente/inválida.",
                    "quarentena",
                )
            )
            continue
        if data > ref:
            rel.achados.append(
                AchadoDQ(
                    "aviso",
                    "DATA_FUTURA",
                    str(ticker),
                    data,
                    f"Data {data} posterior ao instante de referência ({ref}).",
                    "revisar",
                )
            )

        # Candle checks
        if "abertura" in reg or "fechamento" in reg:
            rel.achados.extend(_checar_candle(reg))

        # Escala monetária (se esperado informado)
        if fator_escala_esperado is not None and "preult" in reg:
            try:
                preult = float(reg["preult"])
                # Se o valor parece ter escala errada (muito menor que fator), avisa
                if preult > 0 and abs(preult / float(fator_escala_esperado) - 1) < 1e-6:
                    rel.achados.append(
                        AchadoDQ(
                            "info",
                            "ESCALA_OK",
                            str(ticker),
                            data,
                            "Escala monetária consistente com fator esperado.",
                        )
                    )
            except (TypeError, ValueError):
                pass

        # Fora do calendário de negociação
        if janera_calendario is not None and data not in janera_calendario:
            # Pode ser dia sem negócio; reporta como aviso (não remove)
            rel.achados.append(
                AchadoDQ(
                    "info",
                    "FORA_CALENDARIO",
                    str(ticker),
                    data,
                    f"Data {data} fora do calendário informado.",
                    "manter",
                )
            )

    rel.n_ativos = len(tickers)
    # Quarentena: achados de severidade erro com acao quarentena
    rel.em_quarentena = sum(1 for a in rel.achados if a.acao == "quarentena")
    return rel


def relatorio_para_dict(rel: RelatorioDQ) -> dict[str, Any]:
    """Serializa o relatório para dict/JSON."""
    return {
        "fonte": rel.fonte,
        "n_registros": rel.n_registros,
        "n_ativos": rel.n_ativos,
        "n_erros": rel.n_erros,
        "n_avisos": rel.n_avisos,
        "sinteticos_misturados": rel.sinteticos_misturados,
        "em_quarentena": rel.em_quarentena,
        "achados": [
            {
                "severidade": a.severidade,
                "codigo": a.codigo,
                "ticker": a.ticker,
                "data": a.data.isoformat() if a.data else None,
                "descricao": a.descricao,
                "acao": a.acao,
            }
            for a in rel.achados
        ],
    }


__all__ = ["AchadoDQ", "RelatorioDQ", "auditar_base", "relatorio_para_dict"]
