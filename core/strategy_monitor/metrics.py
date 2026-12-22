"""Métricas causais de desempenho para Strategy Monitor (P16).

Reusa `core.research.optimizacao.metricas` e `core.validation.engine`
para computar Sharpe, Sortino, Calmar, MDD, profit factor, hit rate,
expectância, exposição e turnover de forma point-in-time.
"""

from __future__ import annotations

from core.research.optimizacao import metricas as _metricas


def sharpe_ratio(retornos: list[float]) -> float:
    """Sharpe anualizado (√252) de uma série de retornos diários."""
    if len(retornos) < 2:
        return 0.0
    m = _metricas(retornos)
    return float(m["sharpe"])


def max_drawdown(equity_curve: list[float]) -> float:
    """MDD sobre equity curve (inclui capital inicial como ponto 0)."""
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    mdd = 0.0
    for p in equity_curve:
        if p > peak:
            peak = p
        elif peak > 0:
            dd = (peak - p) / peak
            if dd > mdd:
                mdd = dd
    return mdd


def profit_factor(ganhos: float, perdas: float) -> float:
    """Profit factor = ganhos totais / perdas totais absolutas."""
    if perdas <= 0:
        return float("inf") if ganhos > 0 else 0.0
    return ganhos / perdas


def hit_rate(trades_ganhadores: int, total_trades: int) -> float:
    """Taxa de acertos = trades vencedores / total."""
    if total_trades <= 0:
        return 0.0
    return trades_ganhadores / total_trades


def expectancy(retornos_por_trade: list[float]) -> float:
    """Expectância = retorno médio por trade."""
    if not retornos_por_trade:
        return 0.0
    return sum(retornos_por_trade) / len(retornos_por_trade)


def compute_window_metrics(
    retorno: float,
    equity_curve: list[float],
    num_operacoes: int,
    custos: float,
    trades_ganhadores: int = 0,
    retorno_medio_trade: float = 0.0,
    exposicao: float = 0.0,
    turnover: float = 0.0,
    pnl_realizado: float = 0.0,
    pnl_nao_realizado: float = 0.0,
) -> dict[str, float]:
    """Agrega métricas de uma janela de observação.

    Devolve um dict com todas as métricas usadas pelo detetor de
    deterioração e pelo health snapshot.
    """
    mdd = max_drawdown(equity_curve)
    # Retornos diários aproximados a partir da equity curve (se disponível)
    retornos_diarios: list[float] = []
    if len(equity_curve) >= 2:
        for i in range(1, len(equity_curve)):
            prev = equity_curve[i - 1]
            curr = equity_curve[i]
            if prev > 0:
                retornos_diarios.append(curr / prev - 1.0)
    sharpe = sharpe_ratio(retornos_diarios)
    sortino = _metricas(retornos_diarios)["sortino"] if retornos_diarios else 0.0
    calmar = (retorno / mdd) if mdd > 0 else 0.0
    pf = profit_factor(
        max(retorno, 0.0) + custos, abs(min(retorno, 0.0)) + custos
    )
    return {
        "retorno": retorno,
        "mdd": mdd,
        "sharpe": sharpe,
        "sortino": sortino,
        "calmar": calmar,
        "profit_factor": pf,
        "hit_rate": hit_rate(trades_ganhadores, num_operacoes),
        "expectancy": expectancy([retorno_medio_trade] * num_operacoes) if num_operacoes else 0.0,
        "num_operacoes": float(num_operacoes),
        "exposicao": exposicao,
        "turnover": turnover,
        "custos": custos,
        "pnl_realizado": pnl_realizado,
        "pnl_nao_realizado": pnl_nao_realizado,
        "sample_size": len(retornos_diarios),
    }


__all__ = [
    "sharpe_ratio",
    "max_drawdown",
    "profit_factor",
    "hit_rate",
    "expectancy",
    "compute_window_metrics",
]
