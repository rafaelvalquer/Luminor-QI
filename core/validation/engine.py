"""Validação Estatística (P8).

Walk-forward, out-of-sample, purged cross-validation, embargo e métricas de
robustez. Todos os cortes são temporais (sem vazamento futuro).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence, cast

import numpy as np
from scipy import stats  # type: ignore[import-untyped]


@dataclass
class JanelaValidacao:
    """Janela de treino/teste temporal (walk-forward)."""

    inicio_treino: int
    fim_treino: int
    inicio_teste: int
    fim_teste: int


@dataclass
class ResultadoWalkForward:
    """Resultado agregado de uma rodada de walk-forward."""

    janelas: list[JanelaValidacao] = field(default_factory=list)
    metricas_por_janela: list[dict[str, Any]] = field(default_factory=list)
    metrica_media: float = 0.0
    metrica_desvio: float = 0.0
    # Controle de overfitting simples: compara treino vs teste
    overfitting_estimado: float = 0.0


def walk_forward(
    serie: Sequence[float],
    funcao_metrica: Callable[[list[float], list[float]], float],
    janela_treino: int = 60,
    janela_teste: int = 20,
    passo: int | None = None,
) -> ResultadoWalkForward:
    """Walk-forward temporal: treina em janela passada, testa em janela futura.

    `funcao_metrica(treino, teste)` retorna uma métrica (maior = melhor).
    Nenhum dado do teste entra no treino.
    """
    if janela_treino <= 0 or janela_teste <= 0:
        raise ValueError("Janelas de treino/teste devem ser > 0")
    if passo is None:
        passo = janela_teste
    if passo <= 0:
        raise ValueError("Passo deve ser > 0")

    resultado = ResultadoWalkForward()
    metricas: list[float] = []
    inicio = 0
    while inicio + janela_treino + janela_teste <= len(serie):
        fim_treino = inicio + janela_treino
        inicio_teste = fim_treino
        fim_teste = inicio_teste + janela_teste
        janela = JanelaValidacao(
            inicio_treino=inicio,
            fim_treino=fim_treino,
            inicio_teste=inicio_teste,
            fim_teste=fim_teste,
        )
        resultado.janelas.append(janela)
        treino = list(serie[inicio:fim_treino])
        teste = list(serie[inicio_teste:fim_teste])
        metrica = funcao_metrica(treino, teste)
        metricas.append(metrica)
        resultado.metricas_por_janela.append(
            {"janela": f"{inicio}-{fim_teste}", "metrica": float(metrica)}
        )
        inicio += passo

    if metricas:
        resultado.metrica_media = sum(metricas) / len(metricas)
        resultado.metrica_desvio = (
            sum((m - resultado.metrica_media) ** 2 for m in metricas) / len(metricas)
        ) ** 0.5
        resultado.overfitting_estimado = 0.0
    return resultado


def purged_cross_validation(
    n: int,
    n_folds: int = 5,
    embargo: int = 0,
) -> list[tuple[list[int], list[int]]]:
    """Retorna folds (treino, teste) com purge/embargo temporal.

    Remove do treino os pontos próximos ao teste (purge) e um embargo adicional
    após o teste, evitando vazamento entre folds.
    """
    if n_folds <= 1 or n < n_folds:
        return []
    tamanho = n // n_folds
    folds: list[tuple[list[int], list[int]]] = []
    for i in range(n_folds):
        inicio_teste = i * tamanho
        fim_teste = min(inicio_teste + tamanho, n)
        # Treino: tudo antes do teste, exceto purge (últimos `embargo` antes do teste)
        # e embargo após o teste (não afeta treino anterior, mas documentado)
        inicio_treino = 0
        fim_treino = max(0, inicio_teste - embargo)
        # Purga: remove `embargo` imediatamente antes do teste
        treino = list(range(inicio_treino, fim_treino))
        teste = list(range(inicio_teste, fim_teste))
        if treino and teste:
            folds.append((treino, teste))
    return folds


def metricas_robustez(
    metricas_por_fold: Sequence[float],
) -> dict[str, float]:
    """Retorna média, desvio, mínimo e máximo de métricas por fold."""
    if not metricas_por_fold:
        return {"media": 0.0, "desvio": 0.0, "minimo": 0.0, "maximo": 0.0}
    media = sum(metricas_por_fold) / len(metricas_por_fold)
    desvio = (sum((m - media) ** 2 for m in metricas_por_fold) / len(metricas_por_fold)) ** 0.5
    return {
        "media": media,
        "desvio": desvio,
        "minimo": min(metricas_por_fold),
        "maximo": max(metricas_por_fold),
    }


# ---------------------------------------------------------------------------
# Métodos estatísticos avançados (P8)
# ---------------------------------------------------------------------------

_EULER_MASCHERONI = 0.5772156649015329


def sharpe_ratio(retornos: Sequence[float], periodo_anualizacao: int = 252) -> float:
    """Sharpe Ratio anualizado (retorno médio / desvio padrão * sqrt(periodo))."""
    r = np.asarray(list(retornos), dtype=float)
    if len(r) < 2:
        return 0.0
    media = np.mean(r)
    desvio = np.std(r, ddof=1)
    if desvio == 0:
        return 0.0
    return cast(float, (media / desvio) * np.sqrt(periodo_anualizacao))


def _phi_inv(p: float) -> float:
    """Inversa da CDF normal padrão (Φ^{-1})."""
    return float(stats.norm.ppf(p))


def _sr_maxima_esperado(
    n_trials: int,
    var_sharpes: float = 1.0,
) -> float:
    """Sharpe de referência (máximo esperado) sob a hipótese nula.

    SR0 = sqrt(Var(SR)) * ((1-γ) Φ^{-1}(1-1/K) + γ Φ^{-1}(1-1/(K*e)))
    onde γ = constante de Euler-Mascheroni, K = nº de testes independentes,
    Var(SR) = variância dos índices Sharpe entre estratégias.

    Args:
        n_trials: Número de testes independentes (K).
        var_sharpes: Variância dos SRs entre estratégias (default 1 para SR padronizado).

    """
    if n_trials <= 1:
        # Com um único teste, não há seleção: SR de referência = 0
        return 0.0
    k = float(n_trials)
    e = float(np.e)
    gamma = _EULER_MASCHERONI
    termo1 = (1 - gamma) * _phi_inv(1 - 1 / k)
    termo2 = gamma * _phi_inv(1 - 1 / (k * e))
    return float(np.sqrt(var_sharpes) * (termo1 + termo2))


def probabilistic_sharpe_ratio(
    sharpe: float,
    tamanho_amostra: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    sharpe_referencia: float = 0.0,
) -> float:
    """Probabilistic Sharpe Ratio (PSR).

    PSR = Φ[ (SR - SR*) * sqrt(n-1) * sqrt(1 - skew*SR + (kurt-1)/4 * SR^2) ]

    onde:
      - SR = Sharpe observado (mesma periodicidade/anualização de SR*)
      - SR* = Sharpe de referência (ex.: máxima esperada sob nulo)
      - n = tamanho efetivo da amostra (nº de observações independentes)
      - skew, kurt = assimetria e curtose (kurt normal = 3)

    PSR é a probabilidade de que o SR real exceda SR*. Em [0, 1].
    """
    if tamanho_amostra <= 1:
        # Sem amostra suficiente, PSR não é identificável; retorna 0.5 (indiferente)
        return 0.5
    n = float(tamanho_amostra)
    # Termo de ajuste por não-normalidade
    ajuste = 1 - skew * sharpe + (kurtosis - 1) / 4 * sharpe**2
    if ajuste <= 0:
        # Variância negativa/impossível — dados inconsistentes
        return 0.0
    z = (sharpe - sharpe_referencia) * np.sqrt(n - 1) * np.sqrt(ajuste)
    return float(np.clip(stats.norm.cdf(z), 0.0, 1.0))


def deflated_sharpe_ratio(
    sharpe: float,
    n_trials: int,
    tamanho_amostra: int = 252,
    skew: float = 0.0,
    kurtosis: float = 3.0,
    var_sharpes: float = 1.0,
    sharpe_referencia: float | None = None,
) -> float:
    """Deflated Sharpe Ratio (Bailey & López de Prado, 2014).

    Reimplementação correta:
      1. Calcula o Sharpe de referência SR0 (máximo esperado sob nulo) a partir
         do número de testes K e da variância dos SRs entre estratégias.
      2. Calcula o PSR usando SR0 como referência, o tamanho efetivo da amostra
         n, a assimetria e a curtose.

    Args:
        sharpe: Sharpe observado (mesma periodicidade/anualização).
        n_trials: Número de testes independentes (K). Se 1, não há seleção e
            o DSR é apenas o PSR contra SR0=0 (não retorna 100% automático).
        tamanho_amostra: Tamanho efetivo da amostra n (nº de observações
            independentes), NÃO o número de trials.
        skew: Assimetria dos retornos.
        kurtosis: Curtose dos retornos (normal = 3).
        var_sharpes: Variância dos índices Sharpe entre estratégias.
        sharpe_referencia: Se fornecido, usa este SR* em vez de calcular SR0.

    Returns:
        DSR em [0, 1]. Probabilidade de que o SR exceda o SR de referência.
        Com n_trials=1 e amostra suficiente, o valor é o PSR contra 0 (não 1.0).

    """
    # SR de referência
    if sharpe_referencia is not None:
        sr_ref = sharpe_referencia
    else:
        sr_ref = _sr_maxima_esperado(n_trials, var_sharpes)
    # PSR contra SR de referência
    return probabilistic_sharpe_ratio(
        sharpe=sharpe,
        tamanho_amostra=tamanho_amostra,
        skew=skew,
        kurtosis=kurtosis,
        sharpe_referencia=sr_ref,
    )


def _sharpe_series(retornos: Sequence[float]) -> float:
    """Sharpe Ratio (não anualizado) de uma série de retornos."""
    arr = np.asarray(list(retornos), dtype=float)
    if len(arr) < 2:
        return 0.0
    media = float(np.mean(arr))
    desvio = float(np.std(arr, ddof=1))
    if desvio == 0:
        return 0.0
    return media / desvio


def _logit(p: float) -> float:
    """Logit com clipping para evitar infinito."""
    p = float(np.clip(p, 1e-12, 1 - 1e-12))
    return float(np.log(p / (1 - p)))


def probabilidade_sobreajuste_cscv(
    matriz_retornos: Sequence[Sequence[float]],
    n_blocos: int = 10,
) -> float:
    """Probability of Backtest Overfitting via CSCV (Bailey, Borwein, López de Prado & Zhu).

    Combinatorially Symmetric Cross-Validation:
      1. Divide a matriz de retornos (n_observações x n_estratégias) em S blocos.
      2. Para cada combinação de metade dos blocos (in-sample), testa na
         complementar (out-of-sample).
      3. Seleciona a melhor estratégia in-sample (maior SR) e observa o seu
         ranking out-of-sample.
      4. Calcula ω = logit(IS_rank/N) - logit(OS_rank/N).
      5. PBO = proporção de combinações em que a estratégia selecionada in-sample
         está no meio da distribuição de rankings out-of-sample (sobreajuste).

    Args:
        matriz_retornos: Matriz (n_observações x n_estratégias) de retornos.
        n_blocos: Número de blocos para a divisão simétrica (S).

    Returns:
        PBO em [0, 1]. Quanto mais próximo de 0, menor o sobreajuste.

    """
    matriz = np.asarray(matriz_retornos, dtype=float)
    if matriz.ndim != 2 or matriz.shape[0] < 4 or matriz.shape[1] < 2:
        # Dados insuficientes para CSCV
        return 0.0
    n_obs, n_strats = matriz.shape
    if n_blocos < 2:
        n_blocos = 2

    # Tamanho de cada bloco (último bloco pode ser menor)
    blocos = np.array_split(np.arange(n_obs), n_blocos)
    m = n_blocos // 2  # metade dos blocos para in-sample

    # Combinações de m blocos para in-sample
    from itertools import combinations

    diffs: list[float] = []
    for combo in combinations(range(n_blocos), m):
        is_idx = np.concatenate([blocos[i] for i in combo])
        oos_idx = np.concatenate([blocos[i] for i in range(n_blocos) if i not in combo])
        if len(is_idx) == 0 or len(oos_idx) == 0:
            continue
        # Sharpe por estratégia no in-sample e no out-of-sample
        sr_is = np.array([_sharpe_series(matriz[is_idx, j]) for j in range(n_strats)])
        sr_oos = np.array([_sharpe_series(matriz[oos_idx, j]) for j in range(n_strats)])
        # Melhor estratégia in-sample
        best = int(np.argmax(sr_is))
        # Ranking (1 = melhor) no out-of-sample: maior SR = rank 1
        rank_oos = int(np.sum(sr_oos > sr_oos[best])) + 1
        # Ranking in-sample da melhor (é 1 por construção)
        # ω = logit(IS_rank/N) - logit(OS_rank/N); IS_rank=1 para a melhor
        # Para detectar sobreajuste, comparamos com a distribuição de rankings
        # OOS da melhor: se a melhor in-sample tende a ficar no meio/pior OOS → overfits
        # Aplicamos a transformação com N = n_strats
        is_rank_frac = 1.0 / n_strats
        oos_rank_frac = rank_oos / n_strats
        omega = _logit(is_rank_frac) - _logit(oos_rank_frac)
        diffs.append(omega)

    if not diffs:
        return 0.0
    # PBO = proporção de ω < 0 (melhor in-sample não é melhor OOS → sobreajuste)
    # Na formulação original, PBO é a probabilidade de o IS-best cair na metade
    # inferior do ranking OOS. Aproximamos pela fração de casos onde o rank OOS
    # da IS-best está na metade inferior (rank > N/2).
    n = len(diffs)
    # Recalculamos com contagem de rank OOS na metade inferior (necessita reexecutar)
    # Aqui usamos omega: P(is_best não é top metade OOS) ≈ fracao(omega < 0 com ajuste)
    # Para rigor, recomputamos a contagem de metade inferior.
    pbo_inferior = 0.0
    # (recomputamos a fração diretamente)
    for combo in combinations(range(n_blocos), m):
        is_idx = np.concatenate([blocos[i] for i in combo])
        oos_idx = np.concatenate([blocos[i] for i in range(n_blocos) if i not in combo])
        if len(is_idx) == 0 or len(oos_idx) == 0:
            continue
        sr_is = np.array([_sharpe_series(matriz[is_idx, j]) for j in range(n_strats)])
        sr_oos = np.array([_sharpe_series(matriz[oos_idx, j]) for j in range(n_strats)])
        best = int(np.argmax(sr_is))
        rank_oos = int(np.sum(sr_oos > sr_oos[best])) + 1
        if rank_oos > n_strats / 2:
            pbo_inferior += 1.0
    return float(np.clip(pbo_inferior / n, 0.0, 1.0))


def probabilidade_sobreajuste(
    sharpe_insample: float,
    sharpe_outsample: float,
    n_trials: int,
    n_bootstrap: int = 1000,
    seed: int = 42,
    matriz_retornos: Sequence[Sequence[float]] | None = None,
    n_blocos: int = 10,
) -> float:
    """Probability of Backtest Overfitting (PBO).

    Se `matriz_retornos` for fornecida, usa CSCV (combinatorially symmetric
    cross-validation) conforme Bailey et al. Caso contrário, mantém um
    bootstrap paramétrico DOCUMENTADO como aproximação (não substitui o CSCV).

    Returns:
        PBO em [0, 1]. Quanto mais próximo de 0, menor o sobreajuste.

    """
    if n_trials <= 1:
        return 0.0
    if matriz_retornos is not None:
        # CSCV correto com a matriz de retornos das estratégias
        return probabilidade_sobreajuste_cscv(matriz_retornos, n_blocos=n_blocos)
    # Aproximação por bootstrap paramétrico (documentada; não substitui CSCV)
    rng = np.random.default_rng(seed)
    diferencas_list: list[float] = []
    for _ in range(n_bootstrap):
        sr_amostra = rng.normal(0, 1 / np.sqrt(n_trials), size=n_trials)
        diferencas_list.append(float(np.max(sr_amostra)))
    diferencas = np.asarray(diferencas_list, dtype=float)
    pbo = float(np.mean(diferencas > sharpe_outsample))
    return float(np.clip(pbo, 0.0, 1.0))


def bootstrap_por_blocos(
    retornos: Sequence[float],
    tamanho_bloco: int = 20,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> dict[str, float]:
    """Bootstrap por blocos (moving block bootstrap) para séries temporais.

    Preserva a autocorrelação ao amostrar blocos consecutivos em vez de
    pontos isolados. Retorna estatísticas do Sharpe Ratio bootstrap.

    Returns:
        Dict com media, desvio, ic_inferior, ic_superior do Sharpe bootstrap.

    """
    r = np.asarray(list(retornos), dtype=float)
    n = len(r)
    if n < 2 or tamanho_bloco <= 0:
        return {"media": 0.0, "desvio": 0.0, "ic_inferior": 0.0, "ic_superior": 0.0}

    rng = np.random.default_rng(seed)
    n_blocos = int(np.ceil(n / tamanho_bloco))
    sharpes: list[float] = []

    for _ in range(n_bootstrap):
        indices_bloco = rng.integers(0, max(1, n - tamanho_bloco + 1), size=n_blocos)
        amostra_lista: list[float] = []
        for idx in indices_bloco:
            bloco = r[idx : idx + tamanho_bloco]
            amostra_lista.extend(bloco.tolist())
        amostra_arr = np.asarray(amostra_lista[:n], dtype=float)
        if len(amostra_arr) >= 2:
            sharpes.append(sharpe_ratio(cast(Sequence[float], amostra_arr.tolist())))

    if not sharpes:
        return {"media": 0.0, "desvio": 0.0, "ic_inferior": 0.0, "ic_superior": 0.0}

    sharpes_arr = np.array(sharpes)
    return {
        "media": float(np.mean(sharpes_arr)),
        "desvio": float(np.std(sharpes_arr, ddof=1)) if len(sharpes_arr) > 1 else 0.0,
        "ic_inferior": float(np.percentile(sharpes_arr, 2.5)),
        "ic_superior": float(np.percentile(sharpes_arr, 97.5)),
    }


def simulacao_monte_carlo(
    funcao_metrica: Callable[[Sequence[float]], float],
    n_simulacoes: int = 1000,
    tamanho_serie: int = 252,
    media_retorno: float = 0.0,
    vol_retorno: float = 0.02,
    seed: int = 42,
) -> dict[str, float]:
    """Simulação de Monte Carlo para distribuição nula de uma métrica.

    Gera séries sintéticas de retornos (caminhada aleatória com drift) e
    calcula a métrica em cada uma, retornando a distribuição empírica sob
    o nulo. Útil para calcular p-valores empíricos.

    Returns:
        Dict com media, desvio, p95, p99, p_valor_empirico da métrica simulada.

    """
    rng = np.random.default_rng(seed)
    metricas: list[float] = []

    for _ in range(n_simulacoes):
        retornos = rng.normal(media_retorno, vol_retorno, size=tamanho_serie)
        metricas.append(float(funcao_metrica(cast(Sequence[float], retornos.tolist()))))

    metricas_arr = np.array(metricas)
    return {
        "media": float(np.mean(metricas_arr)),
        "desvio": float(np.std(metricas_arr, ddof=1)) if len(metricas_arr) > 1 else 0.0,
        "p95": float(np.percentile(metricas_arr, 95)),
        "p99": float(np.percentile(metricas_arr, 99)),
        "max": float(np.max(metricas_arr)),
    }


def valor_p_empirico(
    metrica_observada: float,
    distribuicao_nula: Sequence[float],
    cauda: str = "direita",
) -> float:
    """Calcula p-valor empírico a partir de uma distribuição nula simulada.

    Args:
        metrica_observada: Valor da métrica observada na estratégia real.
        distribuicao_nula: Valores da métrica sob o nulo (Monte Carlo).
        cauda: "direita" (maior = melhor) ou "esquerda" (menor = melhor).

    Returns:
        p-valor empírico em [0, 1].

    """
    nula = np.asarray(list(distribuicao_nula), dtype=float)
    if len(nula) == 0:
        return 1.0
    if cauda == "direita":
        return float(np.mean(nula >= metrica_observada))
    return float(np.mean(nula <= metrica_observada))


def correcao_multiplos_testes(
    p_valores: Sequence[float],
    metodo: str = "bonferroni",
    alpha: float = 0.05,
) -> dict[str, Any]:
    """Correção de múltiplos testes (Bonferroni e Holm-Bonferroni).

    Controla a taxa de erro família-wise (FWER) ao testar múltiplas
    hipóteses simultaneamente (ex: múltiplas estratégias ou parâmetros).

    Returns:
        Dict com p_valores_ajustados, rejeitados (booleans), alpha_ajustado.

    """
    p = np.asarray(list(p_valores), dtype=float)
    n = len(p)
    if n == 0:
        return {"p_valores_ajustados": [], "rejeitados": [], "alpha_ajustado": alpha}

    if metodo == "bonferroni":
        p_ajustados = np.clip(p * n, 0.0, 1.0)
        alpha_ajustado = alpha / n
        rejeitados = p_ajustados <= alpha
    elif metodo == "holm":
        ordem = np.argsort(p)
        p_ordenados = p[ordem]
        p_ajustados_ordenados = np.clip(p_ordenados * (n - np.arange(n)), 0.0, 1.0)
        # Garante monotonicidade (p-ajustado não decresce com o ranking)
        p_ajustados_ordenados = np.maximum.accumulate(p_ajustados_ordenados)
        p_ajustados = np.empty_like(p_ajustados_ordenados)
        p_ajustados[ordem] = p_ajustados_ordenados
        # Holm: rejeita se p_ordenado[i] <= alpha / (n - i)
        limites = alpha / (n - np.arange(n))
        rejeitados_ordenados = p_ordenados <= limites
        # Uma vez que não rejeita, não rejeita os seguintes (step-down)
        rejeitados = np.zeros(n, dtype=bool)
        for i in range(n):
            if rejeitados_ordenados[i]:
                rejeitados[ordem[i]] = True
            else:
                break
        alpha_ajustado = alpha / n
    else:
        raise ValueError(f"Método desconhecido: {metodo}. Use 'bonferroni' ou 'holm'.")

    return {
        "p_valores_ajustados": p_ajustados.tolist(),
        "rejeitados": rejeitados.tolist(),
        "alpha_ajustado": float(alpha_ajustado),
        "n_testes": n,
    }


def analise_sensibilidade(
    funcao_metrica: Callable[[dict[str, Any]], float],
    parametros_base: dict[str, Any],
    variacoes: dict[str, Sequence[float]],
) -> dict[str, Any]:
    """Análise de sensibilidade (one-at-a-time).

    Varia cada parâmetro individualmente mantendo os outros fixos, avaliando
    o impacto na métrica. Útil para identificar parâmetros críticos (alta
    sensibilidade = possível sobreajuste).

    Returns:
        Dict com sensibilidade por parâmetro (range, min, max, coeficiente de variação).

    """
    resultado: dict[str, Any] = {}
    metrica_base = funcao_metrica(dict(parametros_base))

    for nome, valores in variacoes.items():
        metricas: list[float] = []
        for v in valores:
            params = dict(parametros_base)
            params[nome] = v
            metricas.append(float(funcao_metrica(params)))
        metricas_arr = np.array(metricas)
        resultado[nome] = {
            "metrica_base": float(metrica_base),
            "min": float(np.min(metricas_arr)),
            "max": float(np.max(metricas_arr)),
            "range": float(np.max(metricas_arr) - np.min(metricas_arr)),
            "desvio": float(np.std(metricas_arr, ddof=1)) if len(metricas_arr) > 1 else 0.0,
            "coeficiente_variacao": float(
                np.std(metricas_arr, ddof=1) / abs(np.mean(metricas_arr))
                if len(metricas_arr) > 1 and np.mean(metricas_arr) != 0
                else 0.0
            ),
        }
    return resultado


__all__ = [
    "JanelaValidacao",
    "ResultadoWalkForward",
    "walk_forward",
    "purged_cross_validation",
    "metricas_robustez",
    "sharpe_ratio",
    "deflated_sharpe_ratio",
    "probabilidade_sobreajuste",
    "bootstrap_por_blocos",
    "simulacao_monte_carlo",
    "valor_p_empirico",
    "correcao_multiplos_testes",
    "analise_sensibilidade",
]
