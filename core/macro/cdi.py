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