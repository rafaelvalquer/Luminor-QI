"""Validação temporal consistente (V6.2 ETAPA 6 item 16).

Suporta Expanding/Rolling, com purga/embargo e janelas de treino/teste
(60/126/252/504). Em cada fold, o treino (aquecimento de indicadores) vem
antes do teste com um intervalo de embargo; a avaliação roda apenas na janela
de teste, via motor com execução em abertura e custos configurados.

Retorna métricas out-of-sample por fold e agregadas (retorno composto, Sharpe,
n trades, % folds positivos), além de comparação com Buy & Hold no mesmo teste.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

from core.execution import ExecucaoConfig
from core.research.dados import Candle, avaliar_estrategia, buy_and_hold


@dataclass
class ConfigWF:
    modo: str = "expanding"          # "expanding" | "rolling"
    janela_treino: int = 252         # usado em rolling (expanding ignora)
    janela_teste: int = 126
    passo: int = 63
    embargo: int = 5                 # barras entre treino e teste (sem operar na transição)
    min_train: int = 252


def _slice(candles: Sequence[Candle], a: int, b: int) -> list[Candle]:
    return list(candles[a:b])


def _fold_slices(n: int, cfg: ConfigWF):
    """Gera (inicio_teste, fim_teste, inicio_treino, fim_treino) em índices."""
    i = cfg.min_train
    while i + cfg.janela_teste <= n:
        te = i + cfg.janela_teste
        if cfg.modo == "rolling":
            ts = max(0, i - cfg.janela_treino)
        else:
            ts = 0
        # treino termina `embargo` barras antes do teste
        ft = max(0, i - cfg.embargo)
        yield i, te, ts, ft
        i += cfg.passo


def walk_forward_eval(
    candles: Sequence[Candle],
    strategy_fn: Callable[..., int],
    params: dict,
    cfg: ExecucaoConfig,
    wf: ConfigWF,
    *,
    sinal_motor: Callable[[Sequence[Candle], int], int] | None = None,
) -> dict:
    """Executa walk-forward e devolve folds + agregados.

    Se `sinal_motor` for fornecido, usa avaliar_sinal_motor (sinal com acesso a
    candles completos, ex. volume real); caso contrário, avaliar_estrategia.
    """
    n = len(candles)
    if n < wf.min_train + wf.janela_teste + 1:
        return {"erro": "dados_insuficientes", "n": n}

    folds = []
    oos_rets = []
    bh_rets = []
    rets_nao_sobrepostos = []
    bh_nao_sobrepostos = []
    ocupados = []  # (start, end) de testes já usados para composição não sobreposta
    for ts, te, tss, fte in _fold_slices(n, wf):
        test = _slice(candles, ts, te)
        hist = _slice(candles, tss, fte)  # aquecimento (antes do teste, com embargo)
        if len(test) < 20 or len(hist) < 50:
            continue
        try:
            if sinal_motor is not None:
                from core.research.dados import avaliar_sinal_motor
                m = avaliar_sinal_motor(test, sinal_motor, cfg, historico_candles=hist)
            else:
                m = avaliar_estrategia(test, strategy_fn, params, cfg, historico_candles=hist)
            bh = buy_and_hold(test, cfg, historico_candles=hist)
            folds.append({
                "treino": [tss, fte], "teste": [ts, te],
                "retorno": m.get("retorno_liq", 0.0),
                "sharpe": m.get("sharpe", 0.0),
                "n_trades": int(m.get("n_trades", 0)),
                "bh_retorno": bh.get("retorno_liq", 0.0),
                "bh_sharpe": bh.get("sharpe", 0.0),
            })
            oos_rets.append(m.get("retorno_liq", 0.0))
            bh_rets.append(bh.get("retorno_liq", 0.0))
            # composição NÃO sobreposta: ignora folds que se sobrepõem a já usados
            if not any(s < te and ts < e for (s, e) in ocupados):
                rets_nao_sobrepostos.append(m.get("retorno_liq", 0.0))
                bh_nao_sobrepostos.append(bh.get("retorno_liq", 0.0))
                ocupados.append((ts, te))
        except Exception:
            continue

    def composto(rets):
        eq = 1.0
        for r in rets:
            eq *= (1.0 + r)
        return eq - 1.0

    def sharpe(rets):
        if len(rets) < 2:
            return 0.0
        m = sum(rets) / len(rets)
        v = math.sqrt(sum((x - m) ** 2 for x in rets) / len(rets))
        return (m / v) * (252 ** 0.5) if v > 0 else 0.0

    return {
        "modo": wf.modo,
        "min_train": wf.min_train,
        "janela_treino": wf.janela_treino,
        "janela_teste": wf.janela_teste,
        "passo": wf.passo,
        "embargo": wf.embargo,
        "n_folds": len(folds),
        "n_folds_sobreposicao": len(folds) - len(rets_nao_sobrepostos),
        "sobreposicao": wf.passo < wf.janela_teste,
        # composição/Sharpe sobre janelas NÃO sobrepostas (V7 Fase 0 item 3.4)
        "retorno_composto": composto(rets_nao_sobrepostos),
        "sharpe_folds": sharpe(rets_nao_sobrepostos),
        "bh_retorno_composto": composto(bh_nao_sobrepostos),
        "folds_positivos": sum(1 for r in oos_rets if r > 0),
        "folds": folds,
        "media_retorno_fold": sum(oos_rets) / len(oos_rets) if oos_rets else 0.0,
    }


def nested_temporal_eval(
    candles: Sequence[Candle],
    strategy_fn: Callable[..., int],
    param_grid: Sequence[dict],
    cfg: ExecucaoConfig,
    wf_outer: ConfigWF,
    *,
    inner_frac: float = 0.5,
    embargo: int = 5,
    selecionar: str = "media_fold",
) -> dict:
    """Validação Temporal Aninhada com purga/embargo.

    Loop externo (walk-forward): para cada fold de teste, o treino é dividido em
    inner-train/inner-test (com purga/embargo), selecionam-se parâmetros no
    inner-train (média de folds internos), e avalia-se UMA vez no teste externo.
    Purga/embargo separam treino/teste em ambos os níveis, evitando vazamento.
    """
    n = len(candles)
    if n < wf_outer.min_train + wf_outer.janela_teste + 1:
        return {"erro": "dados_insuficientes", "n": n}
    # grade limitada para custo; se maior, amostra
    grid = list(param_grid)
    if len(grid) > 40:
        step = len(grid) / 40
        grid = [grid[int(i * step)] for i in range(40)]
    outer_folds = list(_fold_slices(n, wf_outer))
    resultados = []
    for ts, te, tss, fte in outer_folds:
        test = _slice(candles, ts, te)
        train_all = _slice(candles, tss, fte)
        if len(test) < 20 or len(train_all) < 100:
            continue
        # divide train_all em inner-train/inner-test com purga/embargo
        k = max(1, int(len(train_all) * inner_frac))
        inner_train_full = train_all[:k]
        inner_test_full = train_all[k + embargo:]  # embargo após inner-train
        if len(inner_test_full) < 20:
            continue
        # seleção: média de walk-forward dentro do inner-train (expanding simples)
        best_p, best_score = None, -1e18
        for p in grid:
            wf_in = ConfigWF(modo="expanding", janela_treino=max(60, len(inner_train_full) // 3),
                             janela_teste=max(40, len(inner_train_full) // 6),
                             passo=max(20, len(inner_train_full) // 12),
                             embargo=embargo, min_train=max(60, len(inner_train_full) // 3))
            r = walk_forward_eval(inner_train_full, strategy_fn, p, cfg, wf_in)
            if "erro" in r or r["n_folds"] < 2:
                continue
            rets = [f["retorno"] for f in r["folds"]]
            score = sum(rets) / len(rets)
            if score > best_score:
                best_score, best_p = score, p
        if best_p is None:
            continue
        # avaliação no teste externo (warm-up = inner_train_full + parte do train)
        hist = _slice(candles, tss, fte)
        m = avaliar_estrategia(test, strategy_fn, best_p, cfg, historico_candles=hist)
        resultados.append({"teste": [ts, te], "params": best_p,
                          "retorno": m.get("retorno_liq", 0.0),
                          "sharpe": m.get("sharpe", 0.0),
                          "n_trades": int(m.get("n_trades", 0))})
    rets = [r["retorno"] for r in resultados]
    return {
        "n_folds": len(resultados),
        "retorno_composto": _composto(rets),
        "media_fold": (sum(rets) / len(rets)) if rets else 0.0,
        "folds_positivos": sum(1 for r in rets if r > 0),
        "resultados": resultados,
    }


def _composto(rets):
    eq = 1.0
    for r in rets:
        eq *= (1.0 + r)
    return eq - 1.0


def validar_estratégia_temporal(
    candles: Sequence[Candle],
    strategy_fn: Callable[..., int],
    params: dict,
    cfg: ExecucaoConfig,
    min_trains: Sequence[int] = (60, 126, 252, 504),
    **wf_kw,
) -> dict:
    """Roda walk-forward para vários tamanhos de treino (60/126/252/504)."""
    out = {}
    for mt in min_trains:
        if len(candles) < mt + 126 + 1:
            continue
        for modo in ("expanding", "rolling"):
            wf = ConfigWF(modo=modo, min_train=mt, **wf_kw)
            out[f"{modo}_mt{mt}"] = walk_forward_eval(candles, strategy_fn, params, cfg, wf)
    return out


__all__ = ["ConfigWF", "walk_forward_eval", "nested_temporal_eval", "validar_estratégia_temporal"]
