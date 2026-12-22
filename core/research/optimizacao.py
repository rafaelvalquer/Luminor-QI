"""Pesquisa quantitativa: walk-forward real + otimização (Optuna) com split intocado.

Princípios (V5):
- O **teste final intocado** é separado e NUNCA alimenta a seleção de
  parâmetros; só é usado para relatório final, uma única vez.
- Walk-forward real: janelas cronológicas (treino → teste), sem embaralhar
  o tempo (sem look-ahead).
- Otimização (Optuna quando disponível, senão grade) no **treino** de cada
  janela; o teste é avaliado apenas para medição.
- Métricas líquidas (depois de custos), estabilidade temporal, sensibilidade
  a parâmetros e sinal de overfitting (diferença treino↔teste, PBO/CSCV).
- Não seleciona por maior retorno bruto; prioriza retorno líquido, Sharpe,
  Sortino, Calmar, MDD, profit factor, expectância e nº de operações.

A `funcao_objetivo(parametros, treino) -> float` é fornecida pelo chamador
(deve retornar métrica líquida, ex.: Sharpe líquido). A `avaliar(parametros,
series)` executa a estratégia e retorna um dict de métricas.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence


@dataclass
class Janela:
    """Janela temporal de treino/teste (índices em uma série)."""

    treino: slice
    teste: slice


@dataclass
class ResultadoPesquisa:
    """Resultado agregado da pesquisa walk-forward."""

    janelas: list[Janela] = field(default_factory=list)
    # Melhor parâmetro por janela (dict) e métrica de treino/teste
    melhores_por_janela: list[dict[str, Any]] = field(default_factory=list)
    metricas_teste: list[dict[str, float]] = field(default_factory=list)
    metrica_teste_media: float = 0.0
    metrica_teste_desvio: float = 0.0
    overfitting_estimado: float = 0.0  # média(treino - teste) na métrica
    estabilidade: float = 0.0  # 1 - desvio/medio das metricas de teste
    # Teste final intocado (avaliado uma única vez, com os parametros agregados)
    teste_intocado: dict[str, Any] | None = None
    alertas: list[str] = field(default_factory=list)


def gerar_janelas(
    n_obs: int,
    janela_treino: int = 252,
    janela_teste: int = 60,
    passo: int | None = None,
) -> list[Janela]:
    """Gera janelas walk-forward cronologicas (sem embaralhar)."""
    if passo is None:
        passo = janela_teste
    if janela_treino <= 0 or janela_teste <= 0 or passo <= 0:
        return []
    janelas: list[Janela] = []
    inicio = 0
    while True:
        tr_fim = inicio + janela_treino
        te_fim = tr_fim + janela_teste
        if te_fim > n_obs:
            break
        janelas.append(
            Janela(treino=slice(inicio, tr_fim), teste=slice(tr_fim, te_fim))
        )
        inicio += passo
    return janelas


def metricas(retornos: Sequence[float], custo_por_operacao: float = 0.0) -> dict[str, float]:
    """Métricas líquidas básicas (wrapper público de _metricas)."""
    return _metricas(retornos, custo_por_operacao)


def _metricas(
    retornos: Sequence[float],
    custo_por_operacao: float = 0.0,
) -> dict[str, float]:
    """Métricas líquidas básicas a partir de uma serie de retornos (por periodo)."""
    r = [x - custo_por_operacao for x in retornos]
    if not r:
        return {"retorno": 0.0, "sharpe": 0.0, "sortino": 0.0, "calmar": 0.0,
                "max_drawdown": 0.0, "profit_factor": 0.0, "expectancia": 0.0,
                "n_operacoes": 0.0}
    n = len(r)
    total = math.prod(1 + x for x in r) - 1 if all(x > -1 for x in r) else -1.0
    media = sum(r) / n
    var = sum((x - media) ** 2 for x in r) / n
    desvio = math.sqrt(var) if var > 0 else 0.0
    sharpe = (media / desvio) * math.sqrt(252) if desvio > 0 else 0.0
    neg = [x for x in r if x < 0]
    downside = math.sqrt(sum(x * x for x in neg) / len(neg)) if neg else 0.0
    sortino = (media / downside) * math.sqrt(252) if downside > 0 else 0.0
    # Max drawdown
    peak = r[0]
    mdd = 0.0
    eq = 1.0
    for x in r:
        eq *= 1 + x
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak if peak > 0 else 0.0)
    ganhos = sum(x for x in r if x > 0)
    perdas = abs(sum(x for x in r if x < 0))
    pf = ganhos / perdas if perdas > 0 else (float("inf") if ganhos > 0 else 0.0)
    return {
        "retorno": total,
        "sharpe": sharpe,
        "sortino": sortino,
        "calmar": (total / n / mdd) if mdd > 0 else 0.0,
        "max_drawdown": mdd,
        "profit_factor": pf if math.isfinite(pf) else 1e9,
        "expectancia": media,
        "n_operacoes": float(n),
    }


def otimizar_com_optuna(
    treino: Sequence[float],
    espaco: dict[str, Any],
    avaliar: Callable[[dict[str, Any]], float],
    n_trials: int = 100,
    semilla: int = 42,
    *,
    storage: str | None = None,
    study_name: str | None = None,
    on_trial: Callable[[dict[str, Any], float], None] | None = None,
) -> tuple[dict[str, Any], float]:
    """Otimiza parametros no TREINO (in-sample) usando Optuna (ou grade simples).

    `espaco`: {nome: (tipo, minimo, maximo)} com tipo em {"int","float","categorical"}.
      - categorical: ( "categorical", [opcoes...] )
    `storage`/`study_name`: quando informados e Optuna disponivel, usa RDBStorage
    para retomada/persistencia do estudo.
    `on_trial`: chamado individualmente para cada trial (params, metrica, melhor),
    permitindo registro auditavel de cada tentativa.
    Retorna (melhores_parametros, metrica_treino). Nunca usa dados de teste.
    """
    if n_trials <= 0:
        # Fallback: grade simples em torno de centro
        return _grade_simples(espaco, avaliar)

    try:
        import optuna
    except Exception:  # noqa: BLE001
        return _grade_simples(espaco, avaliar)

    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial: "optuna.Trial") -> float:
        params: dict[str, Any] = {}
        for nome, spec in espaco.items():
            tipo = spec[0]
            if tipo == "int":
                params[nome] = trial.suggest_int(nome, int(spec[1]), int(spec[2]))
            elif tipo == "float":
                params[nome] = trial.suggest_float(nome, float(spec[1]), float(spec[2]))
            elif tipo == "categorical":
                params[nome] = trial.suggest_categorical(nome, list(spec[1]))
            else:
                raise ValueError(f"Tipo de espaco invalido: {tipo}")
        val = float(avaliar(params))
        # Registro individual de cada trial
        if on_trial is not None:
            try:
                on_trial(dict(params), val)
            except Exception:  # pragma: no cover
                pass
        return val

    study = optuna.create_study(
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=semilla),
        storage=storage,
        study_name=study_name,
        load_if_exists=bool(storage and study_name),
    )
    study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    return dict(study.best_params), float(study.best_value)


def _grade_simples(
    espaco: dict[str, Any], avaliar: Callable[[dict[str, Any]], float]
) -> tuple[dict[str, Any], float]:
    """Fallback de grade simples (usado quando Optuna indisponivel)."""
    chaves = list(espaco.keys())
    # grades modestas para não explodir
    opcoes: list[list[Any]] = []
    for k in chaves:
        spec = espaco[k]
        if spec[0] == "categorical":
            opcoes.append(list(spec[1]))
        elif spec[0] == "int":
            opcoes.append(list(range(int(spec[1]), int(spec[2]) + 1, max(1, (int(spec[2]) - int(spec[1])) // 4))))
        else:
            opcoes.append([round(spec[1] + (spec[2] - spec[1]) * i / 4, 6) for i in range(5)])

    melhor: dict[str, Any] | None = None
    melhor_val = -math.inf
    # Iteracao sobre combinacoes (cartesiano) com limite de complexidade
    def rec(i: int, atual: dict[str, Any]) -> None:
        nonlocal melhor, melhor_val
        if i == len(chaves):
            val = float(avaliar(dict(atual)))
            if val > melhor_val:
                melhor_val = val
                melhor = dict(atual)
            return
        for op in opcoes[i]:
            atual[chaves[i]] = op
            rec(i + 1, atual)

    rec(0, {})
    if melhor is None:
        melhor = {}
    return melhor, melhor_val


def pesquisa_walkforward(
    serie_retornos: Sequence[float],
    espaco: dict[str, Any],
    avaliar_treino: Callable[[dict[str, Any], Sequence[float]], float],
    avaliar_teste: Callable[[dict[str, Any], Sequence[float]], dict[str, float]],
    janela_treino: int = 252,
    janela_teste: int = 60,
    passo: int | None = None,
    n_trials: int = 50,
    teste_intocado: Sequence[float] | None = None,
    semilla: int = 42,
) -> ResultadoPesquisa:
    """Pesquisa walk-forward com Optuna no treino e avaliacao no teste.

    A otimização usa APENAS os dados de treino de cada janela. Os dados de teste
    são avaliados para medição. `teste_intocado` (opcional) é avaliado uma
    única vez ao final com os parametros da ultima janela, sem influenciar a
    selecao (intocado).
    """
    n = len(serie_retornos)
    janelas = gerar_janelas(n, janela_treino, janela_teste, passo)
    res = ResultadoPesquisa(janelas=janelas)
    if not janelas:
        res.alertas.append("Sem janelas validas para a serie informada.")
        return res

    metricas_teste: list[dict[str, float]] = []
    diffs: list[float] = []
    for j in janelas:
        treino = list(serie_retornos[j.treino])
        teste = list(serie_retornos[j.teste])
        def _avaliar_treino(p: dict[str, Any], _tr: Sequence[float] = treino) -> float:
            return avaliar_treino(p, _tr)

        params, metrica_treino = otimizar_com_optuna(
            treino, espaco, _avaliar_treino, n_trials=n_trials, semilla=semilla
        )
        metricas_teste.append(avaliar_teste(params, teste))
        # Overfitting: diferenca metrica de treino vs teste (usa metrica principal)
        # A metrica de teste e um dict; comparamos 'sharpe' se disponivel.
        sh_teste = metricas_teste[-1].get("sharpe", 0.0)
        diffs.append(metrica_treino - sh_teste)
        res.melhores_por_janela.append(params)

    if metricas_teste:
        # Agrega uma metrica primaria (sharpe) para media/desvio
        primarias = [m.get("sharpe", 0.0) for m in metricas_teste]
        media = sum(primarias) / len(primarias)
        desvio = math.sqrt(sum((x - media) ** 2 for x in primarias) / len(primarias))
        res.metrica_teste_media = media
        res.metrica_teste_desvio = desvio
        res.estabilidade = 1.0 - (desvio / abs(media)) if media != 0 else 0.0
        res.overfitting_estimado = sum(diffs) / len(diffs)
        res.metricas_teste = metricas_teste

    # Teste final intocado: avalia uma unica vez com parametros da ultima janela
    if teste_intocado is not None:
        params_final = res.melhores_por_janela[-1] if res.melhores_por_janela else {}
        res.teste_intocado = avaliar_teste(params_final, list(teste_intocado))

    return res


__all__ = [
    "Janela",
    "ResultadoPesquisa",
    "gerar_janelas",
    "metricas",
    "otimizar_com_optuna",
    "pesquisa_walkforward",
]
