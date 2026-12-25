"""Componente centralizado para CDI (SGS 12).

SGS 12 = percentual ao dia (ex: 0.0437 = 0.0437% ao dia).
Conversao: CDI_d = SGS12 / 100 (decimal diario).
Capitalizacao direta pela taxa diaria (preferencial).
Conversao anualizada: CDI_aa = (1 + CDI_d)^252 - 1.
"""
from __future__ import annotations

import math
from typing import Sequence

import pandas as pd

from core.macro.client import fetch_sgs


def cdi_diario_decimal(ano_ini: int, ano_fim: int) -> pd.Series:
    """Retorna serie diaria de CDI em decimal (SGS 12 / 100).

    Sem bfill: valores faltantes ficam NaN (classificar como exploratorio).
    """
    cdi = fetch_sgs(12, ano_ini, ano_fim)
    if not cdi:
        return pd.Series(dtype=float)
    df = pd.DataFrame(cdi, columns=["data", "valor"])
    df["data"] = pd.to_datetime(df["data"])
    df["taxa_diaria"] = df["valor"] / 100.0
    s = df.set_index("data")["taxa_diaria"]
    return s


def capitalizar_cdi(taxa_diaria: pd.Series, patrimonio_inicial: float = 1.0) -> pd.Series:
    """Capitaliza patrimonio pela taxa diaria (composicao diaria).

    Sem bfill: NaN em taxa => sem capitalizacao naquele dia.
    """
    t = taxa_diaria.fillna(0.0)
    fator = (1.0 + t).cumprod()
    return patrimonio_inicial * fator


def cdi_anualizado(taxa_diaria_media: float) -> float:
    """Converte taxa diaria media para anualizada: (1+d)^252 - 1."""
    return (1.0 + taxa_diaria_media) ** 252 - 1.0


def cdi_para_taxa_aa_series(taxa_diaria: pd.Series) -> pd.Series:
    """Converte serie diaria para taxa anualizada equivalente (para backtest_causal).

    backtest_causal espera taxa_caixa_aa (anualizada). Convertemos a taxa diaria
    media em anualizada equivalente.
    """
    d = float(taxa_diaria.dropna().mean()) if len(taxa_diaria.dropna()) > 0 else 0.0
    aa = cdi_anualizado(d)
    return pd.Series(aa, index=taxa_diaria.index)


def _serie_cdi_datas(ini: int, fim: int, datas) -> pd.Series:
    """CDI diario alinhado a datas de equity (ffill apenas de valores passados)."""
    s = cdi_diario_decimal(ini, fim)
    if s is None or len(s) == 0:
        return pd.Series(dtype=float)
    if datas is not None and len(datas) > 0:
        idx = pd.DatetimeIndex([pd.Timestamp(d) for d in datas])
        s = s.reindex(idx, method="ffill")
    return s


def _ano(x):
    return int(x.year) if hasattr(x, "year") else int(x)


def cdi_acumulado(ini: int, fim: int, datas=None) -> tuple[float, int]:
    """Retorno acumulado do CDI no intervalo por composicao diaria.

    Se `datas` for fornecido, o CDI e alinhado a essas datas (ffill de passado).
    Retorna (acumulado, dias_com_taxa). Retorna NaN se houver faltante nao
    preenchevel, para nunca tratar missing como zero silenciosamente.
    """
    ini_a, fim_a = _ano(ini), _ano(fim)
    s = _serie_cdi_datas(ini_a, fim_a, datas)
    if len(s) == 0:
        return float("nan"), 0
    if s.isna().any():
        return float("nan"), int(s.notna().sum())
    return float((1.0 + s).cumprod().iloc[-1] - 1.0), int(len(s))


def sharpe_excedente(
    patrimonio_serie: list[float],
    datas,
    cdi_serie: pd.Series,
    anualizacao: int = 252,
) -> float:
    """Sharpe dos excedentes diarios (retorno - CDI) alinhados por data.

    A primeira referencia de patrimonio nao tem data; `datas` deve ter
    len(patrimonio_serie) - 1 itens. Retorna 0 se houver faltante ou dados
    insuficientes, sinalizando que o excedente nao pode ser calculado.
    """
    if len(patrimonio_serie) < 3 or datas is None or len(datas) != len(patrimonio_serie) - 1:
        return 0.0
    idx = pd.DatetimeIndex([pd.Timestamp(d) for d in datas])
    c = cdi_serie.reindex(idx, method="ffill")
    if c.isna().any():
        return 0.0
    rets = []
    for i in range(1, len(patrimonio_serie)):
        prev = patrimonio_serie[i - 1]
        if prev <= 0:
            return 0.0
        rets.append(patrimonio_serie[i] / prev - 1.0 - float(c.iloc[i - 1]))
    if len(rets) < 3:
        return 0.0
    media = sum(rets) / len(rets)
    var = sum((r - media) ** 2 for r in rets) / (len(rets) - 1)
    if var <= 0:
        return 0.0
    import math
    return float(media / math.sqrt(var) * math.sqrt(anualizacao))