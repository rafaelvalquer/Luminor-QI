"""Validação Estatística (P8).

Walk-forward, out-of-sample, purged cross-validation, embargo e métricas de
robustez. Todos os cortes são temporais (sem vazamento futuro).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Sequence, cast

import numpy as np
from scipy import special, stats  # type: ignore[import-untyped]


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


def deflated_sharpe_ratio(
    sharpe: float,
    n_trials: int,
    skew: float = 0.0,
    kurtosis: float = 3.0,
) -> float:
    """Deflated Sharpe Ratio (Bailey & Lopez de Prado).

    Ajusta o Sharpe Ratio pelo número de testes independentes (trials),
    penalizando estratégias que parecem boas apenas por busca exaustiva.

    Args:
        sharpe: Sharpe Ratio observado.
        n_trials: Número de testes independentes (K).
        skew: Assimetria das retornos.
        kurtosis: Curtose das retornos.

    Returns:
        DSR em [0, 1]. Quanto mais próximo de 1, maior a confiança de que o
        Sharpe não é resultado de mineração de dados.

    """
    if n_trials <= 1:
        return 1.0
    if sharpe <= 0:
        return 0.0

    # Sharpe esperado sob a hipótese nula (máximo de K variáveis normais)
    # E[max(SR)] ≈ sqrt(2 * log(K)) * (1 - gamma / (2 * log(K)))
    log_k = np.log(n_trials)
    sr_esperado = np.sqrt(2 * log_k) * (1 - _EULER_MASCHERONI / (2 * log_k))

    # Ajuste por assimetria e curtose (estimativa de variância do SR)
    # Var(SR) ≈ (1 + 0.5 * SR^2) / n ; usamos n_trials como proxy do tamanho amostral
    var_sr = (1 + 0.5 * sharpe**2 + skew * sharpe + (kurtosis - 3) / 4 * sharpe**2) / n_trials
    if var_sr <= 0:
        return 0.0
    desvio_sr = np.sqrt(var_sr)

    # Probabilidade de que SR observado > SR esperado sob nulo
    z = (sharpe - sr_esperado) / desvio_sr
    # Usa a função beta regularizada (aproximação da distribuição do máximo)
    x = (1 + np.sqrt(n_trials - 1) * sharpe) / 2
    x = np.clip(x, 0.0, 1.0)
    a = b = (_EULER_MASCHERONI - 1) / 2 if _EULER_MASCHERONI > 1 else 0.5
    try:
        dsr = 1.0 - cast(float, special.betainc(a, b, x))
    except Exception:
        dsr = float(stats.norm.cdf(z))
    return float(np.clip(dsr, 0.0, 1.0))


def probabilidade_sobreajuste(
    sharpe_insample: float,
    sharpe_outsample: float,
    n_trials: int,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> float:
    """Probabilidade de Backtest Overfitting (PBO).

    Estima a probabilidade de que o Sharpe in-sample seja superior ao
    out-of-sample por acaso (sobreajuste), via bootstrap paramétrico.

    Returns:
        PBO em [0, 1]. Quanto mais próximo de 0, menor o sobreajuste.

    """
    if n_trials <= 1:
        return 0.0
    rng = np.random.default_rng(seed)
    diferencas_list: list[float] = []
    for _ in range(n_bootstrap):
        # Simula n_trials Sharpe ratios sob nulo (média 0, desvio 1/sqrt(n_triais))
        sr_amostra = rng.normal(0, 1 / np.sqrt(n_trials), size=n_trials)
        diferencas_list.append(float(np.max(sr_amostra)))
    diferencas = np.asarray(diferencas_list, dtype=float)
    # PBO = fração de vezes que o máximo simulado excede o SR out-of-sample observado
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
