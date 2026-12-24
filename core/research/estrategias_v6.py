"""Estratégias quantitativas V6 integradas ao MotorExecucao.

Cada estratégia é uma função causal `sinal(precos, i, **params) -> int`
(1 compra, -1 venda, 0 neutro) que usa exclusivamente dados até o índice i.
São avaliadas via `core.research.dados.avaliar_estrategia` com o motor
homologado MotorExecucao, custos e slippage reais.

Familias experimentais:
  V6-EXP-01 Reversão estatística robusta (mediana/MAD/z-score robusto/quantis)
  V6-EXP-02 Momentum ajustado ao risco (retorno/vol, multi-horizonte, accel)
  V6-EXP-03 Reversão adaptativa (variance ratio movel, autocorrelacao, regime)
  V6-EXP-04 Equilíbrio dinâmico (filtro de Kalman, espaço de estados, resíduos)
  V6-EXP-05 Processos estocásticos (OU, half-life, first-passage)
  V6-EXP-06 Probabilidade condicional (P(retorno futuro positivo | contexto))
  V6-EXP-07 Arbitragem estatística (pares, spread, Kalman, half-life, z-score)
  V6-EXP-08 Força relativa setorial (retorno relativo, ranking transversal)
  V6-EXP-09 Volatilidade dinâmica (EWMA/GARCH, Parkinson, Garman-Klass)
  V6-EXP-10 Regimes de mercado (HMM/GMM/CUSUM/entropia/clustering)
  V6-EXP-11 Regressão probabilística (logística/Ridge/Lasso/ElasticNet)
  V6-EXP-12 ML não linear (RF/GB/Extra Trees)
  V6-EXP-13 Programação genética / regressão simbólica
  V6-EXP-14 Estratégias híbridas (Kalman+reversão, GARCH+momentum, etc.)
  V6-EXP-15 Inteligência adaptativa (mixture of experts, não operar)

Todas preservam causalidade estrita: não usam informações futuras.
"""
from __future__ import annotations

import math
from typing import Any, Callable

import numpy as np

# ---------------------------------------------------------------------------
# Utilitários causais
# ---------------------------------------------------------------------------


def _janela(precos, i, n):
    """Retorna janela precos[max(0, i-n+1):i+1] como array float."""
    inicio = max(0, i - n + 1)
    return np.asarray(precos[inicio : i + 1], dtype=float)


def _retornos(precos, i, n):
    w = _janela(precos, i, n + 1)
    if len(w) < 2:
        return np.array([0.0])
    return np.diff(np.log(w[w > 0])) if np.all(w > 0) else np.diff(w) / np.maximum(w[:-1], 1e-12)


def _mediana(arr):
    return float(np.median(arr)) if len(arr) else 0.0


def _mad(arr, mediana=None):
    if len(arr) == 0:
        return 1e-9
    if mediana is None:
        mediana = _mediana(arr)
    d = np.abs(arr - mediana)
    m = float(np.median(d))
    return m if m > 0 else 1e-9


def _zscore_robusto(valor, serie):
    med = _mediana(serie)
    m = _mad(serie, med)
    if m <= 0:
        return 0.0
    return (valor - med) / m


def _volatilidade(retornos, janela=20):
    if len(retornos) < 2:
        return 1e-6
    return float(np.std(retornos[-janela:], ddof=1)) if len(retornos) >= 2 else 1e-6


# ===========================================================================
# V6-EXP-01 — Reversão estatística robusta
# ===========================================================================


def reversao_estatistica_robusta(precos, i, window=20, z_entrada=2.5, z_saida=0.5,
                                 vol_min=1e-4, volume_rel=1.0, volumes=None,
                                 **kwargs):
    """Entra após desvio extremo (z-score robusto) condicionado à volatilidade
    e volume relativo. Sai quando o z-score se normaliza."""
    if i < window:
        return 0
    w = _janela(precos, i, window)
    prec = w[:-1]
    ret_atual = (w[-1] - w[-2]) / max(w[-2], 1e-12)
    z = _zscore_robusto(ret_atual, np.diff(w) / np.maximum(w[:-1], 1e-12))
    vol = _volatilidade(np.diff(w) / np.maximum(w[:-1], 1e-12))
    if vol < vol_min:
        return 0
    if abs(z) < z_entrada:
        return 0
    # filtro volume relativo (se disponível)
    if volumes is not None and i < len(volumes):
        vw = np.asarray(volumes[max(0, i - window + 1): i + 1], dtype=float)
        if len(vw) > 1 and np.mean(vw[:-1]) > 0:
            vr = vw[-1] / max(np.mean(vw[:-1]), 1e-9)
            if vr < volume_rel:
                return 0
    direcao = 1 if z < -z_entrada else (-1 if z > z_entrada else 0)
    # saida: z-score proximo de zero (reversão parcial já ocorreu)
    if direcao == 0:
        z_saida_atual = abs(_zscore_robusto(ret_atual, np.diff(w) / np.maximum(w[:-1], 1e-12)))
        if z_saida_atual < z_saida:
            return 0
    return direcao


# ===========================================================================
# V6-EXP-02 — Momentum ajustado ao risco
# ===========================================================================


def momentum_ajustado_risco(precos, i, horizonte=20, vol_janela=20, alvo_vol=0.02,
                            min_sharpe=0.0, forca_relativa=None, ref_precos=None,
                            **kwargs):
    """Momentum em múltiplos horizontes escalado por volatilidade (vol targeting).
    Opera somente quando retorno/vol supera min_sharpe."""
    if i < horizonte + vol_janela:
        return 0
    w = _janela(precos, i, max(horizonte, vol_janela) + 1)
    ret_h = (w[-1] - w[-horizonte - 1]) / max(w[-horizonte - 1], 1e-12)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol = float(np.std(rets[-vol_janela:], ddof=1)) if len(rets) >= 2 else 1e-6
    if vol < 1e-6:
        return 0
    sharpe = ret_h / max(vol, 1e-6)
    exposicao = min(1.0, alvo_vol / max(vol, 1e-6))
    # força relativa contra referência (se informada)
    fr_ok = True
    if forca_relativa is not None and ref_precos is not None and i < len(ref_precos):
        rw = _janela(ref_precos, i, horizonte + 1)
        ret_ref = (rw[-1] - rw[-horizonte - 1]) / max(rw[-horizonte - 1], 1e-12)
        fr_ok = ret_h > ret_ref
    if sharpe > min_sharpe and fr_ok and ret_h > 0:
        return 1
    if sharpe < -min_sharpe and fr_ok and ret_h < 0:
        return -1
    return 0


# ===========================================================================
# V6-EXP-03 — Reversão adaptativa
# ===========================================================================


def variancia_ratio_movel(serie, k):
    """Variance Ratio para k períodos. VR≈1 random walk; VR<1 reversão à média."""
    n = len(serie)
    if n < k + 1:
        return 1.0
    rets = np.diff(serie) / np.maximum(serie[:-1], 1e-12)
    if len(rets) < k:
        return 1.0
    var_k = np.var(np.diff(serie[::k]) / np.maximum(serie[:-k:k], 1e-12), ddof=1) if len(serie[::k]) > 1 else 0.0
    var_1 = np.var(rets, ddof=1)
    if var_1 <= 0:
        return 1.0
    return var_k / (k * var_1)


def reversao_adaptativa(precos, i, window=40, vr_k=2, vr_limiar=0.9, z_entrada=2.0,
                        autocorr_limiar=0.1, **kwargs):
    """Reversão só quando VR móvel < limiar (reversão à média) e autocorrelação
    negativa, com z-score robusto de entrada."""
    if i < window:
        return 0
    w = _janela(precos, i, window)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    if len(rets) < vr_k + 2:
        return 0
    vr = variancia_ratio_movel(w, vr_k)
    # autocorrelação lag-1 dos retornos
    if len(rets) >= 3:
        ac1 = np.corrcoef(rets[:-1], rets[1:])[0, 1]
        if not np.isfinite(ac1):
            ac1 = 0.0
    else:
        ac1 = 0.0
    if vr > vr_limiar:
        return 0  # não há evidência de reversão
    if ac1 > -autocorr_limiar:
        return 0
    z = _zscore_robusto(rets[-1], rets[:-1])
    if abs(z) < z_entrada:
        return 0
    return -1 if z > z_entrada else 1


# ===========================================================================
# V6-EXP-04 — Equilíbrio dinâmico (filtro de Kalman simples)
# ===========================================================================


def _kalman_filtro(precos, i, q=1e-4, r=1e-2):
    """Filtro de Kalman 1D (preço = estado + ruído). Retorna (estado, variância)."""
    w = _janela(precos, i, min(i + 1, 200))
    if len(w) < 2:
        return float(w[-1]), 1.0
    x = float(w[0])
    p = 1.0
    for v in w[1:]:
        p = p + q
        k = p / (p + r)
        x = x + k * (v - x)
        p = (1 - k) * p
    return x, p


def equilibrio_dinamico(precos, i, janela=100, q=1e-4, r=1e-2, desvio_entrada=2.0,
                        desvio_saida=0.5, **kwargs):
    """Opera o desvio entre preço observado e equilíbrio estatístico dinâmico
    (Kalman). Compra quando preço << equilíbrio, vende quando >>."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    eq, var_eq = _kalman_filtro(precos, i, q=q, r=r)
    if var_eq <= 0:
        return 0
    z = (w[-1] - eq) / math.sqrt(max(var_eq, 1e-12))
    if z > desvio_entrada:
        return -1
    if z < -desvio_entrada:
        return 1
    # saída: desvio se normalizou
    if abs(z) < desvio_saida:
        return 0
    return 0


# ===========================================================================
# V6-EXP-05 — Processos estocásticos (Ornstein-Uhlenbeck / half-life)
# ===========================================================================


def _half_life_ou(serie):
    """Half-life de reversão à média via regressão OU: dx = theta*(mu-x)dt + sigma dW.
    Retorna (theta, mu, half_life)."""
    if len(serie) < 10:
        return 0.0, float(np.mean(serie)) if len(serie) else 0.0, float("inf")
    x = serie[:-1]
    dx = np.diff(serie)
    # regressão dx = a + b*x
    A = np.vstack([np.ones_like(x), x]).T
    try:
        coef, *_ = np.linalg.lstsq(A, dx, rcond=None)
    except np.linalg.LinAlgError:
        return 0.0, float(np.mean(serie)), float("inf")
    b = coef[1]
    a = coef[0]
    theta = -b
    mu = a / theta if theta != 0 else float(np.mean(serie))
    half_life = math.log(2) / theta if theta > 0 else float("inf")
    return theta, mu, half_life


def processo_estocastico(precos, i, janela=100, half_life_max=60, z_entrada=2.0,
                         prob_recuperacao_min=0.6, **kwargs):
    """OU: se half-life curto e preço desviado com alta probabilidade de
    recuperação, opera na direção da reversão."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    theta, mu, hl = _half_life_ou(w)
    if theta <= 0 or hl > half_life_max or hl == float("inf"):
        return 0
    z = (w[-1] - mu) / max(float(np.std(w, ddof=1)), 1e-9)
    if abs(z) < z_entrada:
        return 0
    # probabilidade simplificada de recuperação (CDF normal da distância ao mu)
    sigma = float(np.std(w, ddof=1)) + 1e-9
    # P(próximo passo volta em direção a mu) ~ Phi(-sign(z)*|z|/sqrt(2))
    prob = 0.5 * (1.0 + math.erf(-math.copysign(1.0, z) * abs(z) / math.sqrt(2.0)))
    if prob < prob_recuperacao_min:
        return 0
    return -1 if z > 0 else 1


# ===========================================================================
# V6-EXP-06 — Probabilidade condicional
# ===========================================================================


def probabilidade_condicional(precos, i, janela=60, horizonte=5, vol_janela=20,
                              expectativa_min=0.0, margem_seguranca=0.0,
                              volumes=None, **kwargs):
    """Estima P(retorno futuro positivo | contexto: tendência, vol, desvio,
      regime, força relativa). Opera quando expectativa líquida > margem."""
    if i < janela + horizonte:
        return 0
    w = _janela(precos, i, janela)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    if len(rets) < 10:
        return 0
    # contexto: tendência (retorno janela), volatilidade, desvio z-score
    ret_janela = (w[-1] - w[0]) / max(w[0], 1e-12)
    vol = float(np.std(rets[-vol_janela:], ddof=1)) if len(rets) >= 2 else 1e-6
    z = _zscore_robusto(rets[-1], rets[:-1])
    # estimativa simples: P(up) = fracão de retornos positivos nos últimos N,
    # ajustado por z-score (reversão) e tendência
    n_pos = int(np.sum(rets[-vol_janela:] > 0))
    p_up = n_pos / max(vol_janela, 1)
    # ajuste: z-score extremo negativo -> maior P(up) (reversão)
    if z < -1.5:
        p_up = min(0.9, p_up + 0.15)
    elif z > 1.5:
        p_up = max(0.1, p_up - 0.15)
    # ajuste tendência
    if ret_janela > 0:
        p_up = min(0.9, p_up + 0.05)
    expectativa = (p_up - 0.5) * 2.0  # -1..1 expectativa direcional
    if expectativa > margem_seguranca and expectativa > expectativa_min:
        return 1
    if expectativa < -margem_seguranca and expectativa < -expectativa_min:
        return -1
    return 0


# ===========================================================================
# V6-EXP-07 — Arbitragem estatística (pares, preço de referência interno)
# ===========================================================================


def _spread_zscore(serie_a, serie_b, janela):
    if len(serie_a) < janela or len(serie_b) < janela:
        return 0.0, 0.0
    a = np.asarray(serie_a[-janela:], dtype=float)
    b = np.asarray(serie_b[-janela:], dtype=float)
    # hedge ratio via regressão simples (sem intercepto forçado pela média)
    if np.std(b) < 1e-9:
        return 0.0, 1.0
    beta = float(np.cov(a, b)[0, 1] / np.var(b))
    spread = a - beta * b
    mu = float(np.mean(spread))
    sigma = float(np.std(spread, ddof=1)) + 1e-9
    z = (spread[-1] - mu) / sigma
    return z, beta


def pares_estatisticos(precos, i, preco_par=None, janela=60, z_entrada=2.0,
                       z_saida=0.5, half_life_max=50, **kwargs):
    """Estratégia de pares comprada de valor relativo (sem venda descoberta).
    Opera quando o spread do par está desviado; direção = reverter para média."""
    if preco_par is None or i < janela:
        return 0
    w = _janela(precos, i, janela)
    wp = _janela(preco_par, i, janela)
    z, beta = _spread_zscore(w, wp, janela)
    if abs(z) < z_entrada:
        return 0
    # half-life do spread
    theta, _, hl = _half_life_ou(w - beta * wp)
    if hl > half_life_max or hl == float("inf"):
        return 0
    # comprado do ativo relativamente barato, venda relativa do par (representada
    # como sinal direcional: se z>0, ativo caro -> vender ativo / comprar par;
    # como não há venda descoberta, sinaliza só a direção relativa)
    return -1 if z > z_entrada else 1


# ===========================================================================
# V6-EXP-08 — Força relativa setorial
# ===========================================================================


def forca_relativa_setorial(precos, i, ref_setor_precos=None, janela=60,
                            ranking_limiar=0.6, **kwargs):
    """Compra ativos com força relativa positiva vs setor; vende quando perde
    a liderança. Sem venda descoberta: sinaliza direção relativa."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    ret_ativo = (w[-1] - w[0]) / max(w[0], 1e-12)
    if ref_setor_precos is None or i >= len(ref_setor_precos):
        # sem referência: usa tendência própria
        return 1 if ret_ativo > 0 else (-1 if ret_ativo < 0 else 0)
    rw = _janela(ref_setor_precos, i, janela)
    ret_setor = (rw[-1] - rw[0]) / max(rw[0], 1e-12)
    rel = ret_ativo - ret_setor
    if rel > ranking_limiar * abs(ret_setor + 1e-9):
        return 1
    if rel < -ranking_limiar * abs(ret_setor + 1e-9):
        return -1
    return 0


# ===========================================================================
# V6-EXP-09 — Volatilidade dinâmica (EWMA / Garman-Klass / Parkinson)
# ===========================================================================


def _vol_ewma(serie_retornos, lambda_=0.94):
    if len(serie_retornos) < 2:
        return 1e-6
    v = float(serie_retornos[0] ** 2)
    for r in serie_retornos[1:]:
        v = lambda_ * v + (1 - lambda_) * (r ** 2)
    return math.sqrt(max(v, 1e-12))


def _vol_garman_klass(aberturas, maximas, minimas, fechamentos):
    """Garman-Klass volatilidade (usa OHLC)."""
    n = len(fechamentos)
    if n < 2:
        return 1e-6
    v = []
    for k in range(1, n):
        ln_hl = math.log(maximas[k] / minimas[k]) ** 2 / (2 * math.log(2))
        ln_co = (math.log(fechamentos[k] / aberturas[k])) ** 2
        gk = 0.5 * ln_hl - (2 * math.log(2) - 1) * ln_co
        v.append(max(gk, 0.0))
    return math.sqrt(float(np.mean(v))) if v else 1e-6


def volatilidade_dinamica(precos, i, janela=60, lambda_=0.94, vol_entrada_alta=0.03,
                          vol_entrada_baixa=0.01, z_entrada=1.5,
                          aberturas=None, maximas=None, minimas=None,
                          **kwargs):
    """Adapta exposição à volatilidade estimada (EWMA + Garman-Klass).
    Alta vol -> reduz exposição / não opera; baixa vol + desvio -> opera."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol_ewma = _vol_ewma(rets, lambda_=lambda_)
    # Garman-Klass se OHLC disponível
    vol_gk = 1e-6
    if aberturas is not None and maximas is not None and minimas is not None:
        a = np.asarray(aberturas[max(0, i - janela + 1): i + 1], dtype=float)
        h = np.asarray(maximas[max(0, i - janela + 1): i + 1], dtype=float)
        l = np.asarray(minimas[max(0, i - janela + 1): i + 1], dtype=float)
        c = np.asarray(fechamentos if fechamentos is not None else w, dtype=float)
        vol_gk = _vol_garman_klass(a, h, l, c)
    vol = max(vol_ewma, vol_gk)
    z = _zscore_robusto(rets[-1], rets[:-1])
    if vol > vol_entrada_alta:
        return 0  # evitar entrar em volatilidade explosiva
    if vol < vol_entrada_baixa and abs(z) > z_entrada:
        return -1 if z > 0 else 1
    return 0


# ===========================================================================
# V6-EXP-10 — Regimes de mercado (HMM/GMM proxy com clustering simples)
# ===========================================================================


def _kmeans_1d(serie, k=3, iteracoes=20, semilla=42):
    rng = np.random.default_rng(semilla)
    x = np.asarray(serie, dtype=float)
    if len(x) < k:
        return np.zeros(len(x), dtype=int), x
    cent = rng.choice(x, size=k, replace=False)
    for _ in range(iteracoes):
        d = np.abs(x[:, None] - cent[None, :])
        labels = np.argmin(d, axis=1)
        novo = np.array([x[labels == c].mean() if np.any(labels == c) else cent[c] for c in range(k)])
        if np.allclose(novo, cent):
            break
        cent = novo
    return labels, cent


def regimes_mercado(precos, i, janela=100, k=3, z_entrada=1.5, **kwargs):
    """Clusters de retorno+volatilidade (K-means 1D proxy). Estratégia distinta
    por regime: tendência (cluster com retorno positivo), reversão (cluster
    extremo), lateralização (cluster próximo da média)."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    if len(rets) < 10:
        return 0
    # feature: retorno recente + volatilidade recente
    feat = rets[-1] / (float(np.std(rets[-20:], ddof=1)) + 1e-9)
    labels, cent = _kmeans_1d(np.append(rets, feat), k=k)
    label_atual = int(labels[-1])
    centro_atual = float(cent[label_atual])
    # regime interpretação: centro positivo -> tendência de alta; negativo -> baixa
    # desvio extremo -> reversão
    z_feat = _zscore_robusto(feat, np.append(rets, feat)[:-1])
    if centro_atual > 0 and z_feat < z_entrada:
        return 1
    if centro_atual < 0 and z_feat > -z_entrada:
        return -1
    if abs(z_feat) > z_entrada:
        return -1 if z_feat > 0 else 1
    return 0


# ===========================================================================
# V6-EXP-11 — Regressão probabilística (logística proxy)
# ===========================================================================


def regressao_probabilistica(precos, i, janela=60, alfa=0.5, limiar=0.55,
                             **kwargs):
    """Regressão logística simplificada (gradiente descido) para prever
    direção do próximo retorno a partir de features: retorno, vol, z-score."""
    if i < janela + 2:
        return 0
    w = _janela(precos, i, janela + 2)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    X = []
    y = []
    for t in range(2, len(rets)):
        feat = np.array([rets[t - 1], rets[t - 2], float(np.std(rets[max(0, t - 10):t], ddof=1))])
        X.append(feat)
        y.append(1.0 if rets[t] > 0 else 0.0)
    if len(X) < 10:
        return 0
    X = np.array(X)
    y = np.array(y)
    # normalização
    mu = X.mean(axis=0)
    sd = X.std(axis=0) + 1e-9
    Xn = (X - mu) / sd
    # gradiente descido logístico
    beta = np.zeros(3)
    lr = 0.1
    for _ in range(200):
        p = 1.0 / (1.0 + np.exp(-np.clip(Xn @ beta, -20, 20)))
        grad = Xn.T @ (p - y) / len(y)
        beta -= lr * grad
    # predição para o próximo retorno (feature atual)
    feat_atual = np.array([rets[-1], rets[-2], float(np.std(rets[-10:], ddof=1))])
    feat_n = (feat_atual - mu) / sd
    p_up = 1.0 / (1.0 + math.exp(-float(feat_n @ beta)))
    if p_up > limiar + alfa:
        return 1
    if p_up < (1 - limiar) - alfa:
        return -1
    return 0


# ===========================================================================
# V6-EXP-13 — Programação genética / regressão simbólica (proxy interpretável)
# ===========================================================================


def expressao_simbolica(precos, i, coeficientes=None, variaveis=None,
                        z_entrada=1.5, **kwargs):
    """Expressão simbólica linear de features (proxy da regressão simbólica GP):
    pred = soma(coef_j * feature_j). Opera quando |pred| > z_entrada."""
    if coeficientes is None:
        coeficientes = {"ret": 1.0, "vol": -0.5, "z": -1.0}
    if i < 30:
        return 0
    w = _janela(precos, i, 30)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    ret = float(rets[-1])
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    z = _zscore_robusto(rets[-1], rets[:-1])
    feats = {"ret": ret, "vol": vol, "z": z}
    pred = sum(coeficientes.get(k, 0.0) * v for k, v in feats.items())
    if pred > z_entrada:
        return 1
    if pred < -z_entrada:
        return -1
    return 0


# ===========================================================================
# V6-EXP-14 — Estratégias híbridas (Kalman + reversão; GARCH/momentum proxy)
# ===========================================================================


def hibrido_kalman_reversao(precos, i, janela=100, q=1e-4, r=1e-2,
                            z_entrada=2.0, vol_min=1e-4, **kwargs):
    """Kalman + reversão: opera reversão somente quando preço está fora do
    equilíbrio dinâmico E volatilidade não é explosiva."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    eq, var_eq = _kalman_filtro(precos, i, q=q, r=r)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    if vol < vol_min:
        return 0
    z = (w[-1] - eq) / math.sqrt(max(var_eq, 1e-12))
    if abs(z) < z_entrada:
        return 0
    return -1 if z > 0 else 1


def hibrido_garch_momentum(precos, i, janela=60, mom_horizonte=20,
                           vol_limiar=0.02, sharpe_min=0.1, **kwargs):
    """GARCH proxy (vol EWMA) + momentum: opera momentum somente quando vol
    está controlada e retorno/vol supera sharpe_min."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol = _vol_ewma(rets, lambda_=0.94)
    if vol > vol_limiar:
        return 0
    ret_m = (w[-1] - w[-mom_horizonte - 1]) / max(w[-mom_horizonte - 1], 1e-12)
    sharpe = ret_m / max(vol, 1e-6)
    if sharpe > sharpe_min and ret_m > 0:
        return 1
    if sharpe < -sharpe_min and ret_m < 0:
        return -1
    return 0


# ===========================================================================
# V6-EXP-15 — Inteligência adaptativa (não operar quando incerto)
# ===========================================================================


def adaptativo_nao_operar(precos, i, janela=60, confianca_min=0.6,
                          vol_limiar=0.04, **kwargs):
    """Decide não operar quando a confiança do sinal é baixa ou vol é alta."""
    if i < janela:
        return 0
    w = _janela(precos, i, janela)
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    if vol > vol_limiar:
        return 0
    # confiança baseada na consistência dos retornos recentes
    ultimos = rets[-10:]
    n_pos = int(np.sum(ultimos > 0))
    confianca = max(n_pos, 10 - n_pos) / 10.0
    if confianca < confianca_min:
        return 0
    direcao = 1 if n_pos >= 6 else (-1 if n_pos <= 4 else 0)
    z = _zscore_robusto(rets[-1], rets[:-1])
    if direcao == 1 and z > 1.0:
        return 0  # overbought, não compra
    if direcao == -1 and z < -1.0:
        return 0  # oversold, não vende
    return direcao


# Registro centralizado: nome -> função
ESTRATEGIAS_V6: dict[str, Callable[..., int]] = {
    "v6_exp_01_reversao_robusta": reversao_estatistica_robusta,
    "v6_exp_02_momentum_risco": momentum_ajustado_risco,
    "v6_exp_03_reversao_adaptativa": reversao_adaptativa,
    "v6_exp_04_equilibrio_dinamico": equilibrio_dinamico,
    "v6_exp_05_processo_estocastico": processo_estocastico,
    "v6_exp_06_probabilidade_condicional": probabilidade_condicional,
    "v6_exp_07_pares_estatisticos": pares_estatisticos,
    "v6_exp_08_forca_relativa_setorial": forca_relativa_setorial,
    "v6_exp_09_volatilidade_dinamica": volatilidade_dinamica,
    "v6_exp_10_regimes_mercado": regimes_mercado,
    "v6_exp_11_regressao_probabilistica": regressao_probabilistica,
    "v6_exp_13_expressao_simbolica": expressao_simbolica,
    "v6_exp_14_hibrido_kalman_reversao": hibrido_kalman_reversao,
    "v6_exp_14_hibrido_garch_momentum": hibrido_garch_momentum,
    "v6_exp_15_adaptativo_nao_operar": adaptativo_nao_operar,
}


def obter_estrategia(nome: str) -> Callable[..., int]:
    return ESTRATEGIAS_V6[nome]


def listar_estrategias() -> list[str]:
    return sorted(ESTRATEGIAS_V6)
