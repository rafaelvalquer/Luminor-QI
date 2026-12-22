"""Classificação de instrumentos e mercados a partir do COTAHIST (BDI).

O COTAHIST registra, por negócio, `codbdi` (código do mercado BDI) e `especi`
(especificidade do título: ON/PN/CI/DRN/UNT/etc.). Este módulo mapeia esses
códigos para um tipo de instrumento e para o mercado (à vista vs derivativos),
permitindo filtrar o universo à vista e separar ações/Units/ETFs/FIIs/BDRs/
opções/etc.

Escala de preço (FATCOT): COTAHIST grava preços com 2 casas decimais implícitas
(ou 0 para preços >= 1000). A conversão correta usa FATCOT da linha.

Referência: tabela de codbdi do BDI (peso/mercado) — ver B3 "Tabela de códigos
do mercado". Valores abaixo cobrem os códigos observados na base 2000-2026.
"""
from __future__ import annotations

from typing import Any

# codbdi -> (mercado, tipo_cobre)
# 78/82: ações à vista (ON/PN/CI); 02: à vista (outros negócios à vista);
# 12: à vista (índices/ETFs/fundos); 34: DRs/BDRs; 96: à vista (ativos financeiros);
# 14: à vista; 36/38: DRs/ativos à vista; 42: à vista.
_CODBDI_MERCADO = {
    "02": "AVISTA",
    "12": "AVISTA",
    "14": "AVISTA",
    "34": "AVISTA",  # BDRs (DRs negociados em RS)
    "36": "AVISTA",
    "38": "AVISTA",
    "42": "AVISTA",
    "78": "AVISTA",
    "82": "AVISTA",
    "96": "AVISTA",
    # Derivativos/mercado a termo (não observados na base à vista; mantidos para
    # evitarem mistura se a fonte mudar).
    "207": "DERIVATIVO",
    "212": "DERIVATIVO",
}

# especificidade -> tipo de instrumento (complementa codbdi)
_ESPECI_TIPO = {
    "ON": "ACAO",      # ação ordinária
    "PN": "ACAO",      # ação preferencial
    "PNB": "ACAO",     # ação preferencial (poder)
    "PNA": "ACAO",
    "CI": "OUTRO",     # células/CI (ex.: ETF/índice composto)
    "DRN": "BDR",      # depósito titular (BDR)
    "DRE": "BDR",
    "ED": "BDR",
    "UNT": "UNIT",     # Unit (REIT/unit)
    "NM": "OUTRO",
    "N1": "OUTRO",
    "N2": "OUTRO",
    "ER": "OUTRO",
    "": "OUTRO",
}


def tipo_instrumento(codbdi: Any, especi: Any) -> str:
    """Classifica o instrumento ('ACAO','BDR','UNIT','ETF','OUTRO','DERIVATIVO').

    A classificação é conservadora: quando não há evidência, 'OUTRO'.
    ETFs são aproximados por codbdi 12/especificidade CI/índice na base; o
    mapeamento fino depende do código do ativo (ex.: suficientes 11/12/13/14).
    """
    especi_raw = str(especi or "").strip().upper()
    # `especi` pode trazer sufixos separados (ex.: "PN  EJ  N1"). Extrai o
    # primeiro token que corresponde a uma especificidade conhecida.
    especi = especi_raw
    for tok in especi_raw.split():
        if tok in _ESPECI_TIPO:
            especi = tok
            break

    codbdi = str(codbdi or "").strip().zfill(3)
    mercado = _CODBDI_MERCADO.get(codbdi, "AVISTA")
    if mercado == "DERIVATIVO":
        return "DERIVATIVO"
    # ETFs por código de negociação (sufixos típicos) não estão em `especi`;
    # a classificação por codbdi/especi aqui é de mercado. Nuance por ativo
    # é feita na camada de classificação por código (ver abaixo).
    tipo = _ESPECI_TIPO.get(especi, "OUTRO")
    codbdi3 = codbdi.zfill(3)
    if especi == "CI" and codbdi3 in ("012", "002", "014"):
        return "ETF"
    return tipo


def mercado(codbdi: Any) -> str:
    """Retorna 'AVISTA' ou 'DERIVATIVO' para o codbdi."""
    return _CODBDI_MERCADO.get(str(codbdi or "").strip().zfill(3), "AVISTA")


def to_candle(reg: dict[str, Any]) -> dict[str, Any] | None:  # noqa: C901
    """Convert a raw COTAHIST record (strings) into a standardized candle (real OHLC).

    Campos (layout oficial B3, 245 bytes):
      - PREABE/PREMAX/PREMIN/PREMED/PREULT/PREOFC/PREOFV/PREEXE: (11)V99 com
        2 casas decimais IMPLÍCITAS -> dividir por 100. NÃO usar FATCOT para
        escala (FATCO é o lote: 1 = unitário, 1000 = lote de mil).
      - VOLTOT: (16)V99 com 2 casas implícitas -> /100.
      - QUATOT: inteiro de ações; TOTNEG: nº de negócios.
      - FATCO: lote (metadado), não fator de cotação decimal.

    Entrada esperada: strings brutas (ou dict com os campos crus). Retorna None
    se não for candle utilizável. NÃO simula OHLC.

    Para a base curada (já em R$, sem bruto), use `candle_de_precos_reais`.
    """
    def _s(*chaves: str) -> str:
        for k in chaves:
            v = reg.get(k)
            if v is not None and str(v).strip() != "":
                return str(v).strip()
        return ""

    def _bruto(*chaves: str) -> float:
        v = _s(*chaves)
        if not v:
            return 0.0
        try:
            return float(v) / 100.0  # 2 casas implícitas
        except (TypeError, ValueError):
            return 0.0

    preabe = _bruto("preabe")
    premax = _bruto("premax")
    premim = _bruto("premim", "premin")
    preult = _bruto("preult")
    voltot = _bruto("voltot")

    def _inteiro(*chaves: str) -> int:
        v = _s(*chaves)
        if not v:
            return 0
        try:
            return int(float(v))
        except (TypeError, ValueError):
            return 0

    quatot = _inteiro("quatot")
    totneg = _inteiro("totneg")
    faccot = _inteiro("faccot")

    data = _s("data_pregao", "data")
    ticker = _s("codneg", "ticker")
    if not data or not ticker:
        return None
    if min(preabe, premax, premim, preult) <= 0:
        return None
    return {
        "ticker": ticker,
        "data": data[:10],
        "abertura": preabe,
        "maxima": premax,
        "minima": premim,
        "fechamento": preult,
        "volume": quatot,
        "volume_financeiro": voltot,
        "numero_negocios": totneg,
        "lote": faccot,
        "mercado": mercado(reg.get("codbdi")),
        "tipo": tipo_instrumento(reg.get("codbdi"), reg.get("especi")),
        "codbdi": str(reg.get("codbdi") or "").strip().zfill(3),
        "especi": str(reg.get("especi") or "").strip().upper(),
        "faccot": faccot,
    }


def candle_de_precos_reais(reg: dict[str, Any]) -> dict[str, Any] | None:  # noqa: C901
    """Convert a record already in R$ (curated base, no implicit decimals) into a candle.

    Usa PREABE/PREMAX/PREMIN/PREULT já escalados, QUATOT, VOLTOT.
    """
    def _f(*chaves: str) -> float:
        for k in chaves:
            v = reg.get(k)
            if v is None or str(v).strip() == "":
                continue
            try:
                return float(v)
            except (TypeError, ValueError):
                continue
        return 0.0

    def _i(*chaves: str) -> int:
        for k in chaves:
            v = reg.get(k)
            if v is None or str(v).strip() == "":
                continue
            try:
                return int(float(v))
            except (TypeError, ValueError):
                continue
        return 0

    data = reg.get("data_pregao") or reg.get("data")
    ticker = reg.get("codneg") or reg.get("ticker")
    if data is None or ticker is None:
        return None
    preabe = _f("preabe")
    premax = _f("premax")
    premim = _f("premin", "premim")
    preult = _f("preult")
    if min(preabe, premax, premim, preult) <= 0:
        return None
    return {
        "ticker": str(ticker),
        "data": str(data)[:10],
        "abertura": preabe,
        "maxima": premax,
        "minima": premim,
        "fechamento": preult,
        "volume": _i("quatot"),
        "volume_financeiro": _f("voltot"),
        "numero_negocios": _i("totneg"),
        "mercado": mercado(reg.get("codbdi")),
        "tipo": tipo_instrumento(reg.get("codbdi"), reg.get("especi")),
        "codbdi": str(reg.get("codbdi") or "").strip().zfill(3),
        "especi": str(reg.get("especi") or "").strip().upper(),
    }


def _to_float(valor: Any) -> float:
    if valor is None or valor == "":
        return 0.0
    try:
        return float(valor)
    except (TypeError, ValueError):
        return 0.0


def chave_unica(reg: dict[str, Any]) -> tuple[Any, ...]:
    """Chave de unicidade que preserva mercados/tipos distintos.

    Inclui (ticker, data, codbdi, especi) para não colidir registros legítimos
    de diferentes mercados/instrumentos com o mesmo ticker/data.
    """
    ticker = str(reg.get("codneg") or reg.get("ticker") or "")
    data = str(reg.get("data_pregao") or reg.get("data") or "")[:10]
    codbdi = reg.get("codbdi")
    if codbdi is None and "codbdi" in reg:
        codbdi = reg.get("codbdi")
    codbdi_str = str(codbdi or "").strip().zfill(3)
    especi = str(reg.get("especi") or "").strip().upper()
    # Se o registro não tem qualquer identificador de mercado/especificidade
    # (ex.: candles já normalizados), a chave cai para (ticker, data).
    if not codbdi_str and not especi:
        return (ticker, data)
    return (ticker, data, codbdi_str, especi)


__all__ = ["tipo_instrumento", "mercado", "to_candle", "candle_de_precos_reais", "chave_unica"]
