"""V7.1 — Benchmark Ibovespa (ETAPA 2.7).

A API SGS **nao** possui a serie 7 (404). O Ibovespa exige fonte dedicada
(B3/provedor). Este modulo:
- aceita uma serie de precos/indice (ou retornos) legitimamente fornecida e
  construz a curva patrimonial e as metricas;
- `carregar_ibov` tenta uma fonte configurada e falha explicitamente (sem inventar)
  se nao houver dado/licenca;
- distingue indice teorico (retorno total do indice) de carteira/ETF investivel
  (custos), e evita dupla contabilizacao de dividendos (usar serie de retorno total
  do indice, nao preco bruto + dividendos manualmente).

Uso tipico: construir serie de retorno total do indice (fonte legitima) e passar
para `curva_e_metricas`.
"""
from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd

from core.benchmark.metrics import medir_tudo, retorno_acumulado


class FonteIndisponivel(RuntimeError):
    pass


def curva_e_metricas(
    retornos: pd.Series | pd.DataFrame,
    periodo_anualizacao: int = 252,
    rf: float = 0.0,
    equity_inicial: float = 1.0,
) -> dict:
    """Curva patrimonial e metricas a partir de retornos (diarios) do indice.

    Aceita Series (ativo unico) ou DataFrame (multi) -> retorna dict com curva
    (Series/DataFrame) e metricas (medir_tudo) para a primeira/coluna unica.
    """
    if isinstance(retornos, pd.DataFrame):
        if retornos.shape[1] != 1:
            raise ValueError("espere uma serie unica (indice) para metricas de Ibovespa")
        retornos = retornos.iloc[:, 0]
    r = pd.Series(retornos).dropna()
    if len(r) < 2:
        raise FonteIndisponivel("serie de retornos do Ibovespa insuficiente")
    equity = equity_inicial * (1.0 + r).cumprod()
    met = medir_tudo(r.values, benchmark=None, mercados=None, rf=rf,
                  periodo_anualizacao=periodo_anualizacao, equity=equity.values)
    met["curva_patrimonio"] = equity
    met["retorno_acumulado"] = float(equity.iloc[-1] / equity_inicial - 1.0)
    return met


def carregar_ibov(
    carregador: Callable[[], pd.Series] | None = None,
    caminho: str | None = None,
) -> pd.Series:
    """Carrega retornos (ou precos) do Ibovespa de fonte legitima.

    Se `carregador` fornecido, usa-o. Se `caminho`, tenta ler CSV com coluna de
    data/preço. Sem ambos/sem dados, levanta FonteIndisponivel (nao inventa).
    Se a serie for preco (nao retorno), converte para retorno internamente.
    """
    if carregador is not None:
        s = carregador()
    elif caminho is not None:
        try:
            df = pd.read_csv(caminho, index_col=0, parse_dates=True)
        except Exception as exc:
            raise FonteIndisponivel(f"falha ao ler {caminho}: {exc}") from exc
        col = df.columns[0]
        s = df[col].astype(float)
    else:
        raise FonteIndisponivel(
            "Ibovespa: informe carregador/caminho de fonte legitima (SGS 7 = 404). "
            "Forneça serie de retorno total do indice.")
    s = pd.Series(s).dropna()
    # se nao parece retorno (valores > 1.5 concentrados), tratar como preco
    if (s > 1.5).mean() > 0.5:
        s = s.pct_change()
    return s
