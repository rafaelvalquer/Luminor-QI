"""V7.1 — Núcleo de métricas de desempenho e alfa/beta (ETAPA 2/4).

Módulo centralizado de avaliação de retornos: taxas de risco ajustado, alfa/beta
(Jensen), excesso sobre benchmarks, tracking error, information ratio, capture
ratios, drawdown, Expected Shortfall, Ulcer, recovery, etc.

Convenções:
- Retornos são por período (ex.: diário). `periodo_anualizacao` (default 252)
  converte para anual.
- Rentabilidade líquida (custos/juros já deduzidos) deve ser passada pelo chamador.
- Alfa/beta via regressão de retornos excedentes (estratégia - rf) sobre
  (mercado - rf), com erro-padrão robusto opcional (Newey-West) quando solicitado.
- Não confundir excesso simples com alfa ajustado ao risco.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np

from core.research.fator_validacao import newey_west_t

_PERIODO_PADRAO = 252


def _v(x: Sequence[float]) -> np.ndarray:
    a = np.asarray(list(x), dtype=float)
    return a[np.isfinite(a)]


def retorno_acumulado(retornos: Sequence[float]) -> float:
    r = _v(retornos)
    if len(r) == 0:
        return float("nan")
    return float(np.prod(1.0 + r) - 1.0)


def cagr(retornos: Sequence[float], periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    if len(r) == 0:
        return float("nan")
    total = float(np.prod(1.0 + r))
    anos = len(r) / periodo_anualizacao
    if anos <= 0 or total <= 0:
        return float("-inf") if total > 0 else float("nan")
    return float(total ** (1.0 / anos) - 1.0)


def volatilidade(retornos: Sequence[float], periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    if len(r) < 2:
        return float("nan")
    return float(np.std(r, ddof=1) * math.sqrt(periodo_anualizacao))


def sharpe(retornos: Sequence[float], rf: float = 0.0,
           periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    if len(r) < 2:
        return float("nan")
    ex = r - rf / periodo_anualizacao
    den = np.std(ex, ddof=1)
    if den == 0:
        return float("nan")
    return float(np.mean(ex) / den * math.sqrt(periodo_anualizacao))


def downside_deviation(retornos: Sequence[float], rf: float = 0.0,
                      periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    if len(r) == 0:
        return float("nan")
    downside = np.minimum(r - rf / periodo_anualizacao, 0.0)
    den = np.sqrt(np.mean(downside ** 2)) * math.sqrt(periodo_anualizacao)
    return float(den)


def sortino(retornos: Sequence[float], rf: float = 0.0,
           periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    if len(r) < 2:
        return float("nan")
    dd = downside_deviation(r, rf, periodo_anualizacao)
    if dd == 0 or not np.isfinite(dd):
        return float("nan")
    ex = np.mean(r) - rf / periodo_anualizacao
    return float(ex / dd * math.sqrt(periodo_anualizacao))


def curva_drawdown(equity: Sequence[float]) -> np.ndarray:
    eq = np.asarray(list(equity), dtype=float)
    if len(eq) == 0:
        return np.array([])
    peak = np.maximum.accumulate(eq)
    return eq / peak - 1.0


def max_drawdown(equity: Sequence[float]) -> float:
    dd = curva_drawdown(equity)
    if len(dd) == 0:
        return float("nan")
    return float(np.min(dd))


def ulcer_index(equity: Sequence[float]) -> float:
    """Ulcer: raiz da média dos quadrados do drawdown (em %)."""
    dd = curva_drawdown(equity)
    if len(dd) == 0:
        return float("nan")
    return float(math.sqrt(np.mean(dd ** 2)) * 100.0)


def recovery_factor(equity: Sequence[float]) -> float:
    """Retorno total / |Max Drawdown| (proteção patrimonial)."""
    eq = np.asarray(list(equity), dtype=float)
    if len(eq) == 0:
        return float("nan")
    mdd = max_drawdown(eq)
    if mdd == 0 or not np.isfinite(mdd):
        return float("inf") if retorno_acumulado(eq - eq + 1) > 0 else float("nan")
    total = float(eq[-1] / eq[0] - 1) if eq[0] else float("nan")
    return float(total / abs(mdd))


def omega(retornos: Sequence[float], limite: float = 0.0) -> float:
    r = _v(retornos)
    if len(r) == 0:
        return float("nan")
    up = r[r > limite].sum()
    down = -r[r <= limite].sum()
    if down == 0:
        return float("inf") if up > 0 else float("nan")
    return float(up / down)


def expected_shortfall(retornos: Sequence[float], confianca: float = 0.95) -> float:
    """Expected Shortfall (CVaR) do retorno, positivo = perda esperada."""
    r = _v(retornos)
    if len(r) == 0:
        return float("nan")
    q = np.quantile(r, 1 - confianca)
    return float(-r[r <= q].mean()) if np.any(r <= q) else 0.0


def _regressao(x: np.ndarray, y: np.ndarray) -> tuple[float, float, float]:
    """Retorna (alfa, beta, r) de y = alfa + beta*x (sem intercepto ajustado à mão)."""
    n = len(x)
    if n < 3:
        return float("nan"), float("nan"), float("nan")
    xm, ym = np.mean(x), np.mean(y)
    sxx = np.sum((x - xm) ** 2)
    if sxx == 0:
        return float("nan"), float("nan"), float("nan")
    beta = float(np.sum((x - xm) * (y - ym)) / sxx)
    alfa = float(ym - beta * xm)
    yp = alfa + beta * x
    ss_res = float(np.sum((y - yp) ** 2))
    ss_tot = float(np.sum((y - ym) ** 2))
    r = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return alfa, beta, r


def alfa_beta(retornos: Sequence[float], mercados: Sequence[float],
             rf: float = 0.0, periodo_anualizacao: int = _PERIODO_PADRAO,
             robusto: bool = False) -> dict:
    """Alfa (Jensen) e beta via retornos excedentes sobre rf.

    alfa_anualizado = alfa_perodo * periodo_anualizacao (aproximação simples).
    Se robusto=True, reporta t HAC (Newey-West) do alfa residual.
    """
    r = _v(retornos)
    m = _v(mercados)
    n = min(len(r), len(m))
    if n < 3:
        return {"alfa": float("nan"), "beta": float("nan"), "r2": float("nan"),
                "alfa_anualizado": float("nan"), "t_alphas_hac": None,
                "n": n}
    r, m = r[:n], m[:n]
    rf_p = rf / periodo_anualizacao
    ex_r = r - rf_p
    ex_m = m - rf_p
    alfa, beta, corr = _regressao(ex_m, ex_r)
    resid = ex_r - (alfa + beta * ex_m)
    t_hac = None
    if robusto and np.isfinite(alfa):
        nw = newey_west_t(resid)
        t_hac = nw.get("hac_t")
    return {"alfa": alfa, "beta": beta, "r2": corr,
            "alfa_anualizado": alfa * periodo_anualizacao,
            "t_alphas_hac": t_hac, "n": n}


def tracking_error(retornos: Sequence[float], benchmark: Sequence[float],
                  periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    b = _v(benchmark)
    n = min(len(r), len(b))
    if n < 2:
        return float("nan")
    te = np.std(r[:n] - b[:n], ddof=1) * math.sqrt(periodo_anualizacao)
    return float(te)


def information_ratio(retornos: Sequence[float], benchmark: Sequence[float],
                    periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    b = _v(benchmark)
    n = min(len(r), len(b))
    if n < 2:
        return float("nan")
    active = r[:n] - b[:n]
    den = np.std(active, ddof=1)
    if den == 0:
        return float("nan")
    return float(np.mean(active) / den * math.sqrt(periodo_anualizacao))


def treynor(retornos: Sequence[float], mercados: Sequence[float], rf: float = 0.0,
           periodo_anualizacao: int = _PERIODO_PADRAO) -> float:
    r = _v(retornos)
    m = _v(mercados)
    n = min(len(r), len(m))
    if n < 3:
        return float("nan")
    r, m = r[:n], m[:n]
    _, beta, _ = _regressao(m - rf / periodo_anualizacao, r - rf / periodo_anualizacao)
    if beta == 0 or not np.isfinite(beta):
        return float("nan")
    return float((np.mean(r) - rf / periodo_anualizacao) / beta * math.sqrt(periodo_anualizacao))


def capture_ratios(retornos: Sequence[float], mercados: Sequence[float],
                 periodo_anualizacao: int = _PERIODO_PADRAO) -> dict:
    """Upside/Downside capture ratio vs mercado."""
    r = _v(retornos)
    m = _v(mercados)
    n = min(len(r), len(m))
    if n < 2:
        return {"upside_capture": float("nan"), "downside_capture": float("nan")}
    r, m = r[:n], m[:n]
    up = m > 0
    down = m < 0
    uc = np.mean(r[up]) / np.mean(m[up]) if np.any(up) and np.mean(m[up]) != 0 else float("nan")
    dc = np.mean(r[down]) / np.mean(m[down]) if np.any(down) and np.mean(m[down]) != 0 else float("nan")
    return {"upside_capture": float(uc) if np.isfinite(uc) else float("nan"),
            "downside_capture": float(dc) if np.isfinite(dc) else float("nan")}


def medir_tudo(retornos: Sequence[float], benchmark: Sequence[float] | None = None,
              mercados: Sequence[float] | None = None, rf: float = 0.0,
              periodo_anualizacao: int = _PERIODO_PADRAO,
              equity: Sequence[float] | None = None) -> dict:
    """Pacote completo de métricas a partir de uma série de retornos (diários)."""
    r = _v(retornos)
    if len(r) == 0:
        return {}
    if equity is None:
        equity = np.cumprod(1.0 + r)
    out = {
        "retorno_acumulado": retorno_acumulado(r),
        "cagr": cagr(r, periodo_anualizacao),
        "volatilidade": volatilidade(r, periodo_anualizacao),
        "sharpe": sharpe(r, rf, periodo_anualizacao),
        "sortino": sortino(r, rf, periodo_anualizacao),
        "max_drawdown": max_drawdown(equity),
        "ulcer_index": ulcer_index(equity),
        "recovery_factor": recovery_factor(equity),
        "omega": omega(r),
        "expected_shortfall_95": expected_shortfall(r, 0.95),
        "downside_deviation": downside_deviation(r, rf, periodo_anualizacao),
        "n_obs": int(len(r)),
    }
    if benchmark is not None:
        b = _v(benchmark)
        n = min(len(r), len(b))
        out["tracking_error"] = tracking_error(r, b, periodo_anualizacao)
        out["information_ratio"] = information_ratio(r, b, periodo_anualizacao)
        if n >= 2:
            active = r[:n] - b[:n]
            out["excesso_sobre_benchmark"] = float(np.mean(active))
    if mercados is not None:
        m = _v(mercados)
        n = min(len(r), len(m))
        ab = alfa_beta(r, m, rf, periodo_anualizacao, robusto=True)
        out.update({"alfa": ab["alfa"], "beta": ab["beta"], "r2": ab["r2"],
                    "alfa_anualizado": ab["alfa_anualizado"],
                    "t_alphas_hac": ab["t_alphas_hac"]})
        out.update(capture_ratios(r, m, periodo_anualizacao))
        out["treynor"] = treynor(r, m, rf, periodo_anualizacao)
    return out
