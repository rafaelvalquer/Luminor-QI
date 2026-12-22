"""Bateria de estrategias sobre o motor de execucao compartilhado (V5).

Roda cada estrategia (causal) em precos multi-ativo, com custos, defasagem
t+1, stop/alvo e mark-to-market, e compara com Buy&Hold. Avalia em janelas
walk-forward e reporta metricas liquidas (media por janela/ativo). Nao usa o
teste para escolher parametros (otimizacao esta em core/research).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Sequence

from core.execution import ExecucaoConfig, MotorExecucao
from core.strategies.strategies import ESTRATEGIAS


def _cmp_lte(a: object, b: object) -> bool:
    """Compara datas/timestamps de forma segura para mypy."""
    da = a.date() if hasattr(a, "date") and callable(a.date) else a
    db = b.date() if hasattr(b, "date") and callable(b.date) else b
    try:
        return bool(da <= db)  # type: ignore[operator]
    except TypeError:
        return False


@dataclass
class ResultadoEstrategia:
    nome: str
    metricas_teste: list[dict[str, float]] = field(default_factory=list)
    retorno_liq_medio: float = 0.0
    sharpe_media: float = 0.0
    mdd_medio: float = 0.0
    n_janelas: int = 0
    alertas: list[str] = field(default_factory=list)


def _rodar_ativo(
    serie: list[tuple[object, float]],
    funcao: Callable[..., int],
    params: dict[str, object],
    cfg: ExecucaoConfig,
) -> dict[str, float]:
    """Roda uma estrategia causal em um ativo (single-series) via MotorExecucao."""
    datas = [d for d, _ in serie]
    precos = [p for _, p in serie]
    idx_por_ts: dict[object, int] = {d: i for i, d in enumerate(datas)}

    def sinal(_ticker: str, ts: object, _preco: float) -> int:
        i = idx_por_ts.get(ts, -1)
        if i < 0:
            j = -1
            ts_cmp = ts.date() if hasattr(ts, "date") and callable(ts.date) else ts
            for k, d in enumerate(datas):
                if _cmp_lte(d, ts_cmp):
                    j = k
                else:
                    break
            i = j
        if i < 0:
            return 0
        return int(funcao(precos[: i + 1], i, **params))

    motor = MotorExecucao(cfg)
    res = motor.executar({"ativo": serie}, sinal)
    return {
        "retorno_liq": res.caixa_final / cfg.capital_inicial - 1.0,
        "mdd": res.max_drawdown / 100.0,
        "n_ordens": len(res.ordens),
        "reconciliado": res.reconciliado,
    }


def rodar_bateria(  # noqa: C901
    precos_por_ativo: dict[str, list[tuple[object, float]]],
    estrategias: dict[str, Callable[..., int]] | None = None,
    parametros: dict[str, dict[str, object]] | None = None,
    janela_treino: int = 252,
    janela_teste: int = 60,
    capital: float = 1_000_000.0,
    taxa_corretagem: float = 0.0030,
    taxa_emolumentos: float = 0.0030,
    slippage: float = 0.0010,
    stop_pct: float = 0.0,
    alvo_pct: float = 0.0,
) -> dict[str, ResultadoEstrategia]:
    """Roda a bateria em janelas cronologicas e agrega metricas no teste."""
    estrategias = estrategias or dict(ESTRATEGIAS)
    parametros = parametros or {}
    ref = max(precos_por_ativo.values(), key=len) if precos_por_ativo else []
    n = len(ref)
    janelas: list[tuple[int, int]] = []
    inicio = 0
    while True:
        tr_fim = inicio + janela_treino
        te_fim = tr_fim + janela_teste
        if te_fim > n:
            break
        janelas.append((tr_fim, te_fim))
        inicio += janela_teste

    nomes = list(estrategias.keys()) + ["buy_and_hold"]
    resultados = {nome: ResultadoEstrategia(nome=nome) for nome in nomes}
    if not janelas:
        for r in resultados.values():
            r.alertas.append("sem janelas validas")
        return resultados

    for (tr_fim, te_fim) in janelas:
        for nome in nomes:
            r = resultados[nome]
            if nome == "buy_and_hold":
                rets = []
                for serie in precos_por_ativo.values():
                    if len(serie) < te_fim:
                        continue
                    p0 = serie[tr_fim - 1][1] if tr_fim - 1 >= 0 else serie[0][1]
                    p1 = serie[min(te_fim - 1, len(serie) - 1)][1]
                    if p0 > 0:
                        rets.append(p1 / p0 - 1.0)
                r.metricas_teste.append({"retorno": _media(rets), "sharpe": 0.0, "n_operacoes": 0.0})
                r.n_janelas += 1
                continue
            funcao = estrategias[nome]
            params = parametros.get(nome, {})
            rets_teste: list[float] = []
            for serie in precos_por_ativo.values():
                if len(serie) < te_fim:
                    continue
                janela = serie[:te_fim]
                cfg_j = ExecucaoConfig(
                    capital_inicial=capital,
                    taxa_corretagem=taxa_corretagem,
                    taxa_emolumentos=taxa_emolumentos,
                    slippage=slippage,
                    stop_pct=stop_pct,
                    alvo_pct=alvo_pct,
                    desfase_execucao=1,
                    fator_alocacao=1.0,
                )
                out = _rodar_ativo(janela, funcao, params, cfg_j)
                rets_teste.append(out["retorno_liq"])
            r.metricas_teste.append({
                "retorno": _media(rets_teste),
                "sharpe": _sharpe(rets_teste),
                "n_operacoes": float(len(rets_teste)),
            })
            r.n_janelas += 1

    for _nome, r in resultados.items():
        if r.metricas_teste:
            rets = [m.get("retorno", 0.0) for m in r.metricas_teste]
            r.retorno_liq_medio = _media(rets)
            r.sharpe_media = _media([m.get("sharpe", 0.0) for m in r.metricas_teste])
            r.n_janelas = len(r.metricas_teste)
    return resultados


def _media(xs: Sequence[float]) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def _desvio(xs: Sequence[float]) -> float:
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def _sharpe(xs: Sequence[float]) -> float:
    xs = list(xs)
    if len(xs) < 2:
        return 0.0
    m = sum(xs) / len(xs)
    d = _desvio(xs)
    return (m / d) * (252 ** 0.5) if d > 0 else 0.0


__all__ = ["ResultadoEstrategia", "rodar_bateria"]
