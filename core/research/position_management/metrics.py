"""V7.3 — Métricas de gestao de posicao (APM).

MFE/MAE (Maximum Favorable/Adverse Excursion), lucro realizado vs nao realizado,
ganho maximo devolvido ao mercado, percentual do movimento favoravel capturado,
eficiencia de saida, tempo ate primeira realizacao/encerramento, capital liberado,
retorno incremental da gestao parcial e custo adicional das realizacoes.

IMPORTANTE: metricas que dependem da trajetoria futura (MFE/MAE, capturacao) sao
de AVALIACAO POSTERIOR, nunca informacao disponivel no momento da decisao.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np
import pandas as pd


@dataclass
class MFE_MAE:
    mfe: float = 0.0   # maior movimentacao favoravel (preço - entrada), por unidade/ativo
    mae: float = 0.0   # maior movimentação adversa (entrada - preço), positiva
    preco_max: float = 0.0
    preco_min: float = 0.0


def tracker_mfe_mae(precos: pd.DataFrame, entrada: float, indice: slice | None = None) -> MFE_MAE:
    """Calcula MFE/MAE de uma posicao dada a serie de precos e preco de entrada."""
    s = precos.iloc[:, 0] if isinstance(precos, pd.DataFrame) else precos
    if indice is not None:
        s = s.iloc[indice]
    v = s.dropna().values
    if len(v) == 0:
        return MFE_MAE()
    return MFE_MAE(mfe=float(v.max() - entrada), mae=float(entrada - v.min()),
                   preco_max=float(v.max()), preco_min=float(v.min()))


def capturado_favoravel(mfe: float, preco_saida: float, entrada: float) -> float:
    """Fração do movimento favorável máximo capturada (0..1, pode >1 se saída acima do MFE medido)."""
    if mfe <= 0:
        return 0.0
    return float((preco_saida - entrada) / mfe)


def ganho_maximo_devolvido(mfe: float, preco_saida: float, entrada: float) -> float:
    """Parte do MFE não capturada (devolvida ao mercado), em unidades de preco."""
    return float(mfe - (preco_saida - entrada))


@dataclass
class EstatisticaOperacao:
    ticker: str
    quantidade: float
    preco_entrada: float
    preco_saida: float | None      # saida integral (se houve)
    pnl_realizado: float
    custos: float
    tempo_dias: int
    n_realizacoes: int
    capital_liberado: float        # soma das vendas parciais (nominal)
    mfe: float
    mae: float
    capturado: float
    devolvido: float
    # estados visitados (estrutural)
    estados: list[str]


def resumo_operacoes(trades: Iterable) -> dict:
    """Resumo a partir de TradeLedger/operacoes (campos esperados).

    Aceita dicionarios/objetos com ticker, quantidade, preco_entrada, preco_saida,
    pnl_realizado, custos_saida/custo_entrada, timestamp_entrada/saida, motivo_saida.
    """
    rows = []
    for t in trades:
        d = t if isinstance(t, dict) else t.__dict__
        rows.append(d)
    if not rows:
        return {"n": 0}
    df = pd.DataFrame(rows)
    pnl = df.get("pnl_realizado", pd.Series([0.0] * len(df)))
    custos = df.get("custo_saida", pd.Series([0.0] * len(df))).fillna(0) + df.get(
        "custo_entrada", pd.Series([0.0] * len(df))).fillna(0)
    return {
        "n": int(len(df)),
        "pnl_liq": float(pnl.sum() - custos.sum()),
        "n_ganhadores": int((pnl - custos > 0).sum()),
        "taxa_acerto": float((pnl - custos > 0).mean()),
        "ganho_medio": float((pnl - custos)[pnl - custos > 0].mean()) if ((pnl - custos) > 0).any() else 0.0,
        "perda_media": float((pnl - custos)[(pnl - custos) < 0].mean()) if ((pnl - custos) < 0).any() else 0.0,
        "profit_factor": _profit_factor(pnl - custos),
    }


def _profit_factor(pnl: pd.Series) -> float:
    g = pnl[pnl > 0].sum()
    p = -pnl[pnl < 0].sum()
    if p == 0:
        return float("inf") if g > 0 else 0.0
    return float(g / p)


def eficiencia_saida(pnl_realizado: float, mfe: float, entrada: float, custos: float) -> float:
    """Retorno líquido normalizado pelo MFE (eficiencia de captura)."""
    if mfe <= 0:
        return 0.0
    return float((pnl_realizado - custos) / mfe)


def estados_ciclo_vida(tem_realizacao_parcial: bool, protegida: bool,
                      exposicao_aumentada: bool, encerrada: bool) -> list[str]:
    """Mapeia flags para os estados de ciclo de vida (estrutural/educativo)."""
    estados = ["ABERTA"]
    if tem_realizacao_parcial:
        estados.append("PARCIALMENTE_REALIZADA")
    if protegida:
        estados.append("PROTEGIDA")
    if exposicao_aumentada:
        estados.append("EXPOSIÇÃO_AUMENTADA")
    if encerrada:
        estados.append("ENCERADA")
    return estados
