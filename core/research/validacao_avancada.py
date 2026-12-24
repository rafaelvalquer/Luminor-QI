"""Módulo de validação científica avançada (V6 — Fase 9).

Implementa:
- Purged Cross-Validation (com embargo)
- White Reality Check (White 2000)
- Hansen SPA (Hansen 2005)
- Block Bootstrap
- Stationary Bootstrap
- Walk-forward expanding/rolling
- Nested Temporal Validation

Referências:
- López de Prado (2018): Purged CV, embargo
- White (2000): A Reality Check for Data Snooping
- Hansen (2005): A Test for Superior Predictive Ability
- Politis & Romano (1994): Stationary Bootstrap
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np
from scipy import stats


def purged_cv_indices(
    n: int, n_splits: int = 5, purge: int = 5, embargo: int = 2
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Gera índices de Purged Cross-Validation com embargo.

    - purge: remove `purge` observações antes do teste (evita leakage de labels sobrepostos)
    - embargo: remove `embargo` observações após o teste

    Retorna lista de (train_indices, test_indices).
    """
    if n < n_splits + purge + embargo + 2:
        return []

    fold_size = n // n_splits
    splits = []

    for i in range(n_splits):
        test_start = i * fold_size
        test_end = min((i + 1) * fold_size, n)
        if test_end <= test_start:
            continue

        test_idx = np.arange(test_start, test_end)

        # Purge: remover observações antes do teste que podem ter labels sobrepostos
        purge_start = max(0, test_start - purge)
        # Embargo: remover observações após o teste
        embargo_end = min(n, test_end + embargo)

        # Train: tudo exceto teste, purge e embargo
        train_mask = np.ones(n, dtype=bool)
        train_mask[test_start:embargo_end] = False
        train_mask[purge_start:test_start] = False
        train_idx = np.where(train_mask)[0]

        if len(train_idx) > 0 and len(test_idx) > 0:
            splits.append((train_idx, test_idx))

    return splits


def block_bootstrap(
    serie: np.ndarray, block_size: int = 10, n_bootstrap: int = 1000, seed: int = 42
) -> np.ndarray:
    """Block Bootstrap (não estacionário).

    Preserva autocorrelação dentro dos blocos.
    Retorna array de shape (n_bootstrap, len(serie)).
    """
    rng = np.random.default_rng(seed)
    x = np.asarray(serie, dtype=float)
    n = len(x)
    if n < block_size:
        return np.array([])

    n_blocks = math.ceil(n / block_size)
    result = np.zeros((n_bootstrap, n))

    for b in range(n_bootstrap):
        # Sortear blocos com reposição
        block_starts = rng.integers(0, n - block_size + 1, size=n_blocks)
        bootstrap = []
        for start in block_starts:
            bootstrap.extend(x[start:start + block_size].tolist())
        result[b] = np.array(bootstrap[:n])

    return result


def stationary_bootstrap(
    serie: np.ndarray, expected_block: float = 10.0, n_bootstrap: int = 1000, seed: int = 42
) -> np.ndarray:
    """Stationary Bootstrap (Politis & Romano 1994).

    Comprimento do bloco é geométrico com média expected_block.
    Preserva estacionariedade.

    Retorna array de shape (n_bootstrap, len(serie)).
    """
    rng = np.random.default_rng(seed)
    x = np.asarray(serie, dtype=float)
    n = len(x)
    if n < 2:
        return np.array([])

    p = 1.0 / expected_block  # probabilidade de iniciar novo bloco
    result = np.zeros((n_bootstrap, n))

    for b in range(n_bootstrap):
        bootstrap = np.zeros(n)
        i = 0
        while i < n:
            # Decidir se inicia novo bloco
            if rng.random() < p or i == 0:
                start = rng.integers(0, n)
            else:
                start = (bootstrap[i - 1] if i > 0 else 0)  # continuar bloco
                # Simplificado: usar índice sequencial
                start = (i - 1) % n
            # Comprimento do bloco (geométrico)
            block_len = rng.geometric(p)
            block_len = min(block_len, n - i)
            for j in range(block_len):
                bootstrap[i + j] = x[(start + j) % n]
            i += block_len
        result[b] = bootstrap

    return result


def white_reality_check(
    estrategia_retornos: np.ndarray,
    benchmark_retornos: np.ndarray,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    """White Reality Check (White 2000).

    Testa se a estratégia tem desempenho superior ao benchmark,
    corrigindo para data snooping (múltiplas hipóteses).

    H0: a estratégia não é superior ao benchmark.
    """
    r_strat = np.asarray(estrategia_retornos, dtype=float)
    r_bench = np.asarray(benchmark_retornos, dtype=float)
    n = min(len(r_strat), len(r_bench))
    if n < 10:
        return {"erro": "amostra_insuficiente"}

    r_strat = r_strat[:n]
    r_bench = r_bench[:n]

    # Diferença de desempenho
    diff = r_strat - r_bench
    t_stat = float(np.mean(diff) / (np.std(diff, ddof=1) / math.sqrt(n))) if np.std(diff, ddof=1) > 0 else 0.0

    # Bootstrap sob H0 (centralizar)
    diff_centered = diff - np.mean(diff)
    rng = np.random.default_rng(seed)
    bootstrap_stats = []
    for _ in range(n_bootstrap):
        # Reamostrar com reposição
        idx = rng.integers(0, n, size=n)
        boot_diff = diff_centered[idx]
        boot_t = float(np.mean(boot_diff) / (np.std(boot_diff, ddof=1) / math.sqrt(n))) if np.std(boot_diff, ddof=1) > 0 else 0.0
        bootstrap_stats.append(boot_t)

    # p-valor: proporção de bootstrap stats >= t_stat observado
    p_valor = float(np.mean(np.array(bootstrap_stats) >= t_stat))

    return {
        "t_stat": t_stat,
        "p_valor": p_valor,
        "superior": bool(p_valor < 0.05),
        "n_bootstrap": n_bootstrap,
    }


def hansen_spa(
    estrategia_retornos: np.ndarray,
    benchmark_retornos: np.ndarray,
    n_bootstrap: int = 1000,
    seed: int = 42,
) -> dict[str, Any]:
    """Hansen SPA (Superior Predictive Ability) test (Hansen 2005).

    Testa se a estratégia tem habilidade preditiva superior ao benchmark.
    Mais poderoso que White Reality Check para estratégias com desempenho negativo.

    H0: a estratégia não tem habilidade preditiva superior.
    """
    r_strat = np.asarray(estrategia_retornos, dtype=float)
    r_bench = np.asarray(benchmark_retornos, dtype=float)
    n = min(len(r_strat), len(r_bench))
    if n < 10:
        return {"erro": "amostra_insuficiente"}

    r_strat = r_strat[:n]
    r_bench = r_bench[:n]

    diff = r_strat - r_bench
    # Usar média dos retornos positivos da diferença (SPA)
    spa_stat = float(np.mean(np.maximum(diff, 0)))

    # Bootstrap
    rng = np.random.default_rng(seed)
    bootstrap_spas = []
    for _ in range(n_bootstrap):
        idx = rng.integers(0, n, size=n)
        boot_diff = diff[idx]
        boot_spa = float(np.mean(np.maximum(boot_diff - np.mean(diff), 0)))
        bootstrap_spas.append(boot_spa)

    p_valor = float(np.mean(np.array(bootstrap_spas) >= spa_stat))

    return {
        "spa_stat": spa_stat,
        "p_valor": p_valor,
        "superior": bool(p_valor < 0.05),
        "n_bootstrap": n_bootstrap,
    }


def walk_forward_expanding(
    dados: np.ndarray, cfg: Any, genoma: Any, janela_minima: int = 100
) -> dict[str, Any]:
    """Walk-forward com janela expansiva.

    Treina com dados [0:i], testa em [i:i+janela_teste].
    Janela de treino cresce a cada iteração.
    """
    n = len(dados)
    if n < janela_minima + 20:
        return {"erro": "dados_insuficientes"}

    janela_teste = 20
    metricas = []

    i = janela_minima
    while i + janela_teste <= n:
        treino = dados[:i]
        teste = dados[i:i + janela_teste]
        # Aqui seria chamado o backtest com o genoma
        metricas.append({
            "treino_size": len(treino),
            "teste_size": len(teste),
            "inicio_teste": i,
        })
        i += janela_teste

    return {
        "n_janelas": len(metricas),
        "metricas": metricas,
    }


def walk_forward_rolling(
    dados: np.ndarray, cfg: Any, genoma: Any, janela_treino: int = 100, janela_teste: int = 20
) -> dict[str, Any]:
    """Walk-forward com janela rolante.

    Treina com dados [i:i+janela_treino], testa em [i+janela_treino:i+janela_treino+janela_teste].
    """
    n = len(dados)
    if n < janela_treino + janela_teste:
        return {"erro": "dados_insuficientes"}

    metricas = []
    i = 0
    while i + janela_treino + janela_teste <= n:
        treino = dados[i:i + janela_treino]
        teste = dados[i + janela_treino:i + janela_treino + janela_teste]
        metricas.append({
            "treino_size": len(treino),
            "teste_size": len(teste),
            "inicio_treino": i,
            "inicio_teste": i + janela_treino,
        })
        i += janela_teste

    return {
        "n_janelas": len(metricas),
        "metricas": metricas,
    }


def nested_temporal_validation(
    n: int, outer_splits: int = 3, inner_splits: int = 3
) -> list[dict[str, Any]]:
    """Nested Temporal Validation.

    Outer loop: walk-forward para avaliação final.
    Inner loop: walk-forward para seleção de hiperparâmetros.

    Retorna lista de splits (outer_train, outer_test, inner_splits).
    """
    outer_fold_size = n // outer_splits
    result = []

    for o in range(outer_splits):
        outer_test_start = o * outer_fold_size
        outer_test_end = min((o + 1) * outer_fold_size, n)
        outer_train = np.arange(0, outer_test_start)
        outer_test = np.arange(outer_test_start, outer_test_end)

        # Inner splits dentro do treino
        inner = purged_cv_indices(len(outer_train), n_splits=inner_splits, purge=2, embargo=1)
        # Ajustar índices para o treino outer
        inner_adjusted = []
        for tr, te in inner:
            inner_adjusted.append((outer_train[tr], outer_train[te]))

        result.append({
            "outer_train": outer_train.tolist(),
            "outer_test": outer_test.tolist(),
            "inner_splits": len(inner_adjusted),
        })

    return result


def holm_bonferroni(pvals) -> list[float]:
    """Ajuste Holm-Bonferroni (FWER). Retorna p-valores ajustados (monotônicos)."""
    import numpy as np
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    ordem = np.argsort(p)
    ajustado = np.empty(m)
    anterior = 0.0
    for rank, idx in enumerate(ordem):
        val = (m - rank) * p[idx]
        anterior = max(anterior, val)
        ajustado[idx] = min(1.0, anterior)
    return ajustado.tolist()


def benjamini_hochberg(pvals) -> list[float]:
    """Ajuste Benjamini-Hochberg (FDR). Retorna p-valores ajustados (monotônicos)."""
    import numpy as np
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    ordem = np.argsort(p)
    ajustado = np.empty(m)
    anterior = 1.0
    for rank in range(m - 1, -1, -1):
        idx = ordem[rank]
        val = p[idx] * m / (rank + 1)
        anterior = min(anterior, val)
        ajustado[idx] = min(1.0, anterior)
    return ajustado.tolist()


def _sharpe(returns: np.ndarray, periodo: int = 252) -> float:
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 2:
        return float("nan")
    den = np.std(r, ddof=1)
    if den == 0:
        return float("nan")
    return float(np.mean(r) / den * math.sqrt(periodo))


def cscv(returns_matrix: np.ndarray, n_splits: int = 16, n_groups: int = 2,
         seed: int = 42) -> dict:
    """Combinatorial Symmetric Cross-Validation (CSCV) — López de Prado.

    returns_matrix: (T, N) retornos de N estrategias ao longo de T periodos.
    Divide o tempo em n_splits blocos, combina grupos (2^n_splits combinações),
    calcula a probabilidade de a estrategia "melhor" na amostra de treino tambem
    ser melhor na de teste (PBO base). Retorna indicadores de overfitting.
    """
    import itertools
    import numpy as np
    X = np.asarray(returns_matrix, dtype=float)
    T, N = X.shape
    if T < n_splits * 2 or N < 2:
        return {"erro": "amostrar_insuficiente"}
    boundaries = np.linspace(0, T, n_splits + 1).astype(int)
    blocos = [X[boundaries[i]:boundaries[i + 1]] for i in range(n_splits)]
    # seleciona a estrategia de melhor Sharpe em cada bloco de teste
    def melhor_sharpe(sub):
        sh = [_sharpe(sub[:, j]) for j in range(N)]
        sh = [s if np.isfinite(s) else -1e9 for s in sh]
        return int(np.argmax(sh))
    # para cada combinacao de metades (grupos), treino=1 grupo, teste=outro
    # usa "conjuntos de blocos": dividir n_splits em 2 metades complementares
    resultados = []
    # modelo simplificado: para cada particao em 2 grupos de blocos (via bit mask)
    for mask in range(1, 2 ** n_splits - 1):
        treino_idx = [i for i in range(n_splits) if (mask >> i) & 1]
        teste_idx = [i for i in range(n_splits) if not ((mask >> i) & 1)]
        if not treino_idx or not teste_idx:
            continue
        treino = np.vstack([blocos[i] for i in treino_idx])
        teste = np.vstack([blocos[i] for i in teste_idx])
        if len(treino) < 10 or len(teste) < 5:
            continue
        b_treino = melhor_sharpe(treino)
        b_teste = melhor_sharpe(teste)
        resultados.append((b_treino, b_teste))
    if not resultados:
        return {"erro": "sem_combinacoes"}
    res = np.array(resultados)
    # probabilidade de a melhor do treino NAO ser a do teste (indicador de IO)
    # PBO aproximado: fracao de combinacoes onde a estratégia do treino nao e a top do teste
    # (usamos rank/indicador binario: a selecionada no treino eh a do teste)
    mesma = np.mean(res[:, 0] == res[:, 1])
    return {
        "n_combinacoes": int(len(res)),
        "prob_mesma_melhor": float(mesma),
        "pbo_estimado": float(1.0 - mesma),
        "n_estrategias": int(N),
        "n_blocos": int(n_splits),
    }


def pbo(returns_matrix: np.ndarray, n_splits: int = 10, seed: int = 42) -> dict:
    """Probability of Backtest Overfitting (PBO) via CSCV simplificado."""
    r = cscv(returns_matrix, n_splits=n_splits, n_groups=2, seed=seed)
    if "pbo_estimado" in r:
        return {"pbo": r["pbo_estimado"],
                "prob_mesma_melhor": r.get("prob_mesma_melhor"),
                "n_combinacoes": r["n_combinacoes"]}
    return {"pbo": float("nan"), "motivo": r.get("erro", "nao_computavel")}


def deflated_sharpe_ratio(returns: np.ndarray, n_observacoes: int | None = None,
                         n_strategias_testeadas: int = 1, periodo: int = 252,
                         sr_variancia: float | None = None) -> dict:
    """Deflated Sharpe Ratio (Bailey & López de Prado 2014).

    Ajusta o Sharpe por numero de estrategias testadas e nao observacoes,
    corrigindo o viés de selecao (max de N Sharpe). SR variancia pode ser
    estimada; se nula, usa aproximacao padrao.
    """
    import math
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    T = len(r) if n_observacoes is None else int(n_observacoes)
    if T < 3:
        return {"erro": "amostrar_insuficiente"}
    sr = float(np.mean(r) / np.std(r, ddof=1) * math.sqrt(periodo))  # Sharpe por periodo * sqrt
    if sr_variancia is None:
        # variancia aproximada de Sharpe sob N tentativas (Bailey)
        sr_variancia = ((4.0 - (math.pi / 2.0)) / 1.0) / max(T - 1, 1)
    # numero de tentativas efetivo (N) e prefator
    N = max(int(n_strategias_testeadas), 1)
    # esperanca do maximo de N SR normais (aproximacao)
    from statistics import NormalDist
    # E[max] aproximado via ordem (usamos gamma aproximado); mantem simples:
    # DSR = (sr - sr0) / sqrt(var_sr) onde sr0 ~ esperanca do maximo
    # aproximacao: sr0 = (1-gamma)*Zinv(1-1/N) + gamma*Zinv(1-1/(N*e))
    gamma = 0.5772156649  # Euler-Mascheroni
    nd = NormalDist()
    z1 = nd.inv_cdf(1 - 1.0 / N) if N > 1 else 0.0
    z2 = nd.inv_cdf(1 - 1.0 / (N * math.e)) if N > 1 else 0.0
    sr0 = (1 - gamma) * z1 + gamma * z2
    # desvio padrao do SR estimado
    var_sr = sr_variancia if sr_variancia and sr_variancia > 0 else (1.0 / max(T - 1, 1))
    denom = math.sqrt(var_sr)
    dsr = (sr - sr0) / denom if denom > 0 else float("nan")
    return {"sharpe": sr, "sr_esperanca_max": float(sr0), "dsr": float(dsr),
            "n_testeadas": N, "n_observacoes": T}


def stationary_bootstrap_sharpe_ci(returns: np.ndarray, expected_block: float = 10.0,
                                 n_bootstrap: int = 1000, seed: int = 42,
                                 alpha: float = 0.05, periodo: int = 252) -> dict:
    """IC do Sharpe via Stationary Bootstrap (Politis & Romano 1994)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    T = len(r)
    if T < max(20, int(expected_block) * 2):
        return {"erro": "amostral_insuficiente"}
    boot = stationary_bootstrap(r, expected_block=expected_block,
                              n_bootstrap=n_bootstrap, seed=seed)
    sh = np.array([_sharpe(b, periodo) for b in boot])
    sh = sh[np.isfinite(sh)]
    if len(sh) == 0:
        return {"erro": "sem_sharpe_validos"}
    return {"sharpe": _sharpe(r, periodo),
            "ic_inferior": float(np.quantile(sh, alpha / 2)),
            "ic_superior": float(np.quantile(sh, 1 - alpha / 2)),
            "n_bootstrap": int(len(sh))}
