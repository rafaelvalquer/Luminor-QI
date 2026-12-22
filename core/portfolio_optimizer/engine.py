"""Portfolio Optimization Engine (P11).

Otimização de carteira com:
- Mean-variance (Markowitz): maximizar retorno - λ * variância, com restrições
  (soma dos pesos = 1, pesos >= 0).
- Risk parity: equalizar contribuição de risco (usar variância diagonal / volatilidades).
- Carteiras de referência: equal weight (1/N), minimum variance, max retorno (com
  restrição de volatilidade opcional).

Métricas: retorno esperado, volatilidade, Sharpe (se risco_livre fornecido),
max drawdown sobre série de ativos, concentração (Herfindahl).

Opera sobre matrizes de retornos (n_observacoes x n_ativos) fornecidas.
Não presume dados reais.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import minimize  # type: ignore[import-untyped]

from core.portfolio_optimizer.models import Carteira, ComparacaoCarteiras, ResultadoOtimizacao


def _matriz_retornos(retornos: list[list[float]] | np.ndarray) -> np.ndarray:
    """Matriz numpy (n_obs x n_ativos) a partir de retornos."""
    arr = np.asarray(retornos, dtype=float)
    if arr.ndim == 1:
        # Se for 1D, assume um ativo
        arr = arr.reshape(-1, 1)
    return arr


def _metricas_carteira(
    pesos: np.ndarray,
    retornos: np.ndarray,
    rf: float = 0.0,
) -> tuple[float, float, float, float]:
    """Retorna (retorno_esperado, volatilidade, sharpe, max_drawdown)."""
    # Retornos da carteira por observação
    ret_port = retornos @ pesos
    retorno_esperado = float(np.mean(ret_port))
    vol = float(np.std(ret_port, ddof=1)) if len(ret_port) > 1 else 0.0
    sharpe = (retorno_esperado - rf) / vol if vol > 0 else 0.0
    # Max drawdown sobre a série de valor da carteira (capital=1)
    valor = np.cumprod(1 + ret_port)
    if len(valor) == 0:
        mdd = 0.0
    else:
        peak = np.maximum.accumulate(valor)
        drawdown = (valor - peak) / peak
        mdd = float(-np.min(drawdown)) if len(drawdown) else 0.0
    return retorno_esperado, vol, sharpe, mdd


def _herfindahl(pesos: np.ndarray) -> float:
    """Concentração (Herfindahl-Hirschman) dos pesos."""
    return float(np.sum(pesos**2))


def _criar_carteira(
    nome: str,
    pesos: np.ndarray,
    ativos: list[str],
    retornos: np.ndarray,
    metodo: str,
    rf: float = 0.0,
    observacoes: str = "",
) -> Carteira:
    ret_esperado, vol, sharpe, mdd = _metricas_carteira(pesos, retornos, rf)
    return Carteira(
        nome=nome,
        pesos={a: float(w) for a, w in zip(ativos, pesos, strict=False) if w > 0},
        retorno_esperado=ret_esperado,
        volatilidade=vol,
        sharpe=sharpe,
        max_drawdown=mdd,
        concentracao_herfindahl=_herfindahl(pesos),
        metodo=metodo,
        observacoes=observacoes,
    )


def carteira_equal_weight(ativos: list[str], retornos: np.ndarray, rf: float = 0.0) -> Carteira:
    """Carteira de referência: equal weight (1/N)."""
    n = len(ativos)
    pesos = np.full(n, 1.0 / n)
    return _criar_carteira("equal_weight", pesos, ativos, retornos, "equal_weight", rf)


def carteira_minimo_variancia(ativos: list[str], retornos: np.ndarray, rf: float = 0.0) -> Carteira:
    """Carteira de referência: mínima variância (pesos >= 0, soma = 1)."""
    n = len(ativos)
    # Matriz de covariância
    if n < 2 or retornos.shape[0] < 2:
        return carteira_equal_weight(ativos, retornos, rf)
    cov = np.cov(retornos, rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])

    # Minimiza w' Σ w sujeito a sum(w)=1, w>=0
    def objetivo(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    bounds = [(0.0, 1.0)] * n
    w0 = np.full(n, 1.0 / n)
    res = minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
    pesos = res.x if res.success else w0
    return _criar_carteira("minimo_variancia", pesos, ativos, retornos, "minimo_variancia", rf)


def carteira_max_retorno(
    ativos: list[str],
    retornos: np.ndarray,
    rf: float = 0.0,
    vol_maximo: float | None = None,
) -> Carteira:
    """Carteira de referência: máximo retorno (mean-variance com λ=0), opcional vol_max.

    Sem vol_max: maximiza retorno médio sujeito a soma=1, w>=0 (tende a 100% no
    ativo de maior retorno). Com vol_max, adiciona restrição de volatilidade.
    """
    n = len(ativos)
    if n < 1 or retornos.shape[0] < 2:
        return carteira_equal_weight(ativos, retornos, rf)
    medias = np.mean(retornos, axis=0)
    cov = np.cov(retornos, rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])

    # Maximizar retorno = minimizar -retorno
    def objetivo(w: np.ndarray) -> float:
        return -float(medias @ w)

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    if vol_maximo is not None:
        # Restrição: w' Σ w <= vol_max^2 (ineq: vol_max^2 - w'Σw >= 0)
        constraints.append({"type": "ineq", "fun": lambda w: vol_maximo**2 - float(w @ cov @ w)})
    bounds = [(0.0, 1.0)] * n
    w0 = np.full(n, 1.0 / n)
    res = minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
    pesos = res.x if res.success else w0
    return _criar_carteira("max_retorno", pesos, ativos, retornos, "max_retorno", rf)


def otimizacao_mean_variance(
    ativos: list[str],
    retornos: list[list[float]] | np.ndarray,
    lam: float = 1.0,
    rf: float = 0.0,
    vol_maximo: float | None = None,
) -> ResultadoOtimizacao:
    """Otimização mean-variance (Markowitz): maximizar retorno - λ*variância.

    Resolve com SLSQP sujeito a soma=1, w>=0, e opcional vol_max.
    λ controla aversão ao risco (maior λ → mais conservador).
    """
    mat = _matriz_retornos(retornos)
    n = len(ativos)
    if n == 0 or mat.shape[0] < 2:
        return ResultadoOtimizacao(
            carteira=Carteira(nome="mean_variance", pesos={}, metodo="mean_variance"),
            sucesso=False,
            mensagem="Dados insuficientes para otimização",
        )
    medias = np.mean(mat, axis=0)
    cov = np.cov(mat, rowvar=False)
    if cov.ndim == 0:
        cov = np.array([[float(cov)]])

    def objetivo(w: np.ndarray) -> float:
        # Maximizar (retorno - rf) - λ * variância  => minimizar -(retorno) + λ*var
        retorno = float(medias @ w)
        variancia = float(w @ cov @ w)
        return -(retorno) + lam * variancia

    constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]
    if vol_maximo is not None:
        constraints.append({"type": "ineq", "fun": lambda w: vol_maximo**2 - float(w @ cov @ w)})
    bounds = [(0.0, 1.0)] * n
    w0 = np.full(n, 1.0 / n)
    res = minimize(objetivo, w0, method="SLSQP", bounds=bounds, constraints=constraints)
    if not res.success:
        return ResultadoOtimizacao(
            carteira=Carteira(nome="mean_variance", pesos={}, metodo="mean_variance"),
            sucesso=False,
            mensagem=f"Falha na otimização: {res.message}",
        )
    carteira = _criar_carteira(
        "mean_variance",
        res.x,
        ativos,
        mat,
        "mean_variance",
        rf,
        observacoes=f"lam={lam}, vol_max={vol_maximo}",
    )
    return ResultadoOtimizacao(
        carteira=carteira, sucesso=True, objetivo=-float(res.fun), iteracoes=int(res.nit)
    )


def risk_parity(
    ativos: list[str], retornos: list[list[float]] | np.ndarray, rf: float = 0.0
) -> Carteira:
    """Risk parity considerando covariância.

    Pesos proporcionais à inversa da matriz de covariância (Solução de
    minimizar variância com orçamento de risco marginal igual): w ∝ Σ⁻¹·1,
    normalizados. Isso considera a correlação entre ativos (não apenas 1/vol).
    """
    mat = _matriz_retornos(retornos)
    n = len(ativos)
    if n == 0 or mat.shape[0] < 2:
        return Carteira(nome="risk_parity", pesos={}, metodo="risk_parity")
    # Matriz de covariância (amostras), com regularização de ridge para estabilidade
    cov = np.cov(mat, rowvar=False)
    cov = np.atleast_2d(cov)
    # Ridge pequeno para invertibilidade (ativos idênticos/colineares)
    ridge = 1e-8 * max(1.0, float(np.trace(cov)) / n)
    cov_reg = cov + ridge * np.eye(n)
    try:
        inv = np.linalg.inv(cov_reg)
    except np.linalg.LinAlgError:
        # Fallback: 1/vol se a covariância não for invertível
        vols = np.std(mat, axis=0, ddof=1)
        vols = np.where(vols > 0, vols, 1e-12)
        pesos = (1.0 / vols) / np.sum(1.0 / vols)
        return _criar_carteira("risk_parity", pesos, ativos, mat, "risk_parity", rf)
    alvo = np.ones(n)
    pesos = inv @ alvo
    s = float(np.sum(pesos))
    if not np.isfinite(s) or abs(s) < 1e-12:
        # Fallback: igual peso
        pesos = np.ones(n) / n
    else:
        pesos = pesos / s
    # Garante pesos finitos e positivos (se alguma negativa por regularização, fallback)
    if not np.all(np.isfinite(pesos)) or np.any(pesos < 0):
        vols = np.std(mat, axis=0, ddof=1)
        vols = np.where(vols > 0, vols, 1e-12)
        pesos = (1.0 / vols) / np.sum(1.0 / vols)
    return _criar_carteira("risk_parity", pesos, ativos, mat, "risk_parity_cov", rf)


def comparar_carteiras(
    ativos: list[str],
    retornos: list[list[float]] | np.ndarray,
    rf: float = 0.0,
) -> ComparacaoCarteiras:
    """Compara carteiras de otimização e referências; identifica melhores por critério."""
    mat = _matriz_retornos(retornos)
    result = ComparacaoCarteiras()
    # Otimização mean-variance
    mv = otimizacao_mean_variance(ativos, mat, lam=1.0, rf=rf)
    if mv.sucesso:
        result.carteiras["mean_variance"] = mv.carteira
    # Risk parity
    result.carteiras["risk_parity"] = risk_parity(ativos, mat, rf)
    # Referências
    result.carteiras["equal_weight"] = carteira_equal_weight(ativos, mat, rf)
    result.carteiras["minimo_variancia"] = carteira_minimo_variancia(ativos, mat, rf)
    result.carteiras["max_retorno"] = carteira_max_retorno(ativos, mat, rf)

    # Melhores por critério (se houver mais de uma carteira)
    if result.carteiras:
        result.melhor_sharpe = max(result.carteiras, key=lambda k: result.carteiras[k].sharpe)
        result.menor_volatilidade = min(
            result.carteiras, key=lambda k: result.carteiras[k].volatilidade
        )
        result.menor_drawdown = min(
            result.carteiras, key=lambda k: result.carteiras[k].max_drawdown
        )
        result.melhores_por_criterio = {
            "sharpe": result.melhor_sharpe,
            "volatilidade": result.menor_volatilidade,
            "max_drawdown": result.menor_drawdown,
        }
    return result


__all__ = [
    "carteira_equal_weight",
    "carteira_minimo_variancia",
    "carteira_max_retorno",
    "otimizacao_mean_variance",
    "risk_parity",
    "comparar_carteiras",
]
