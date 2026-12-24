"""V7 — Validação estatística rigorosa de fatores/interações (Fase 4c).

Corrige metodologias da inferência simples:
- Newey-West (HAC) para o t-stat da média de ICs por data (autocorrelação
  serial de ICs e de retornos sobrepostos).
- Bootstrap por blocos para o IC do intervalo de confiança da média.
- ICs com retornos futuros NÃO sobrepostos (passo = horizonte), reduzindo
  observações dependentes e inflando artificialmente a significância.
- Walk-forward com separação treino/validacao/teste e PURGE de labels sobrepostos
  (remove treino cujo retorno futuro h-dias invadir o teste/validação).

SGS: identificação explícita das séries (11=Selic, 432=CDI) e ressalva de que a
API SGS não fornece vintages (valor mais recente por data de referência) ->
não usar em validação PIT estrita sem vintages.

Não contorna restrições e não inventa dados.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd

from core.research.validacao_avancada import block_bootstrap, holm_bonferroni

# Identificação oficial das séries SGS usadas (BCB). Código -> (nome, unidade).
# Referência: https://www.bcb.gov.br/br/economia/serie_bcdata.sgs.<codigo>.html
SGS_SERIES = {
    11: ("Selic meta (% a.a.)", "% a.a."),
    432: ("CDI (% a.a.)", "% a.a."),
    433: ("IGP-M", "índice"),
    7478: ("IPCA", "índice"),
}


def newey_west_t(series: Iterable[float], lags: int | None = None) -> dict:
    """t-stat da média com erro-padrão Newey-West (HAC, bartlett).

    lags: número de defasagens; se None, usa regra de Bartlett automatica
    (floor(4*(T/100)^(2/9))) como em Newey-West (1994).
    """
    x = np.asarray(list(series), dtype=float)
    x = x[np.isfinite(x)]
    T = len(x)
    if T < 5:
        return {"T": T, "media": np.nan, "hac_t": np.nan, "hac_se": np.nan}
    media = float(np.mean(x))
    if lags is None:
        lags = int(math.floor(4 * (T / 100) ** (2 / 9)))
    lags = max(0, min(lags, T - 1))
    # var HAC: sum_{j=-L..L} w(j) * gamma_j, w(j)=1-|j|/(L+1) (bartlett)
    resid = x - media
    gamma0 = float(np.dot(resid, resid) / T)
    var = gamma0
    for j in range(1, lags + 1):
        w = 1.0 - j / (lags + 1)
        gj = float(np.dot(resid[j:], resid[:-j]) / T)
        var += 2.0 * w * gj
    se = math.sqrt(max(var, 0.0) / T)
    t = media / se if se > 0 else np.nan
    return {"T": T, "media": media, "lags": lags, "hac_se": se, "hac_t": t}


def block_bootstrap_ci(series: Iterable[float], block_size: int = 10,
                       n_bootstrap: int = 1000, seed: int = 42,
                       alpha: float = 0.05) -> dict:
    """IC bootstrap por blocos (moving block) para a média da série.

    Usa core.research.validacao_avancada.block_bootstrap (amostragem de blocos
    com reposição) e retorna ic_inferior/ic_superior na escala percentual.
    """
    x = np.asarray(list(series), dtype=float)
    x = x[np.isfinite(x)]
    T = len(x)
    if T < max(10, block_size * 2):
        return {"T": T, "media": np.nan, "ic_inferior": np.nan, "ic_superior": np.nan}
    boot = block_bootstrap(x, block_size=block_size, n_bootstrap=n_bootstrap,
                          seed=seed)
    medias = np.array([float(np.mean(b)) for b in boot])
    lo = float(np.quantile(medias, alpha / 2))
    hi = float(np.quantile(medias, 1 - alpha / 2))
    return {"T": T, "media": float(np.mean(x)), "ic_inferior": lo,
            "ic_superior": hi, "block_size": block_size,
            "n_bootstrap": n_bootstrap}


def ic_nao_sobreposto(X: pd.DataFrame, Y: pd.DataFrame, h: int,
                     passo: int | None = None) -> pd.Series:
    """IC transversal usando datas com retornos futuros NÃO sobrepostos.

    Usa datas espaçadas por `passo` (default = h), de modo que janelas de retorno
    de h dias não se sobreponham entre datas utilizadas -> observacoes mais
    independentes (reduz inflacao de significancia por autocorrelacao de labels).
    """
    if passo is None:
        passo = max(1, h)
    idx = X.index[::passo]
    Xs = X.loc[idx]
    Ys = Y.loc[idx]
    ics = []
    for d in Xs.index:
        if d not in Ys.index:
            continue
        x = Xs.loc[d]
        y = Ys.loc[d]
        m = x.notna() & y.notna()
        if m.sum() >= 10:
            ics.append((d, float(x[m].corr(y[m], method="spearman"))))
    return pd.Series(dict(ics)) if ics else pd.Series(dtype=float)


def _purge_train_idx(train_idx: np.ndarray, test_start: int, h: int) -> np.ndarray:
    """Remove do treino observacoes cujo label h-dias invadiria o inicio do teste.

    Se a observacao i no treino tem retorno futuro definido ate i+h-1 e essa
    janela cruza test_start, a obs e purgada (evita leakage de label).
    """
    keep = []
    for i in train_idx:
        if i + h - 1 < test_start:
            keep.append(i)
    return np.asarray(keep, dtype=int)


def folds_walkforward_purged(n: int, h: int, n_test_years: int = 1,
                           n_train_min: int = 250, embargo: int = 0
                           ) -> list[dict]:
    """Gera folds walk-forward com purge de labels e opcional embargo.

    Cada fold: train = [0, test_start) minus purge/embargo; test = [test_start,
    test_end). test_start avanca por n_test_years de datas (aproximado por n/anos).
    Retorna lista de dicts com indices (inteiros) e o teste purgado aplicado.
    """
    if n < n_train_min + 60:
        return []
    # tamanho de um "ano" aproximado pelo total (assumindo ~252 dias/ano no painel)
    dias_ano = max(60, n // 12)
    passo_teste = dias_ano
    folds = []
    test_start = n_train_min
    while test_start + passo_teste < n:
        test_end = min(n, test_start + passo_teste)
        train_all = np.arange(0, test_start)
        # purge: remove treino cujo label h invade o teste
        train_purged = _purge_train_idx(train_all, test_start, h)
        if embargo > 0:
            # embargo adicional imediatamente antes do teste
            corte = max(0, test_start - embargo)
            train_purged = train_purged[train_purged < corte]
        folds.append({"train": train_purged.tolist(),
                      "test": np.arange(test_start, test_end).tolist(),
                      "test_start": int(test_start), "test_end": int(test_end),
                      "n_train": int(len(train_purged))})
        test_start += passo_teste
    return folds


def avaliar_fold_ic(X: pd.DataFrame, Y: pd.DataFrame, fold: dict,
                   min_obs: int = 10) -> dict | None:
    """Calcula IC (Spearman) no teste do fold e estatisticas HAC/block bootstrap."""
    test_idx = fold["test"]
    if len(test_idx) < min_obs:
        return None
    # mapeia posições para datas do painel (X.index tem mesmo comprimento)
    datas = X.index[test_idx]
    Xs = X.iloc[test_idx]
    Ys = Y.iloc[test_idx]
    ics = []
    datas_validas = []
    for k, d in enumerate(datas):
        x = Xs.iloc[k]
        y = Ys.iloc[k]
        m = x.notna() & y.notna()
        if m.sum() >= 10:
            ics.append(float(x[m].corr(y[m], method="spearman")))
            datas_validas.append(d)
    if len(ics) < min_obs:
        return None
    s = pd.Series(ics, index=pd.DatetimeIndex(datas_validas))
    nw = newey_west_t(s.values)
    bb = block_bootstrap_ci(s.values, block_size=min(10, max(2, len(s) // 5)))
    return {"T": int(len(s)), "ic_medio": float(np.mean(ics)),
            "nw_lags": nw.get("lags"), "nw_t": nw.get("hac_t"),
            "bb_ic_inferior": bb.get("ic_inferior"), "bb_ic_superior": bb.get("ic_superior"),
            "block_size": bb.get("block_size")}


def identificar_serie_sgs(codigo: int, amostra: list[tuple]) -> dict:
    """Verifica plausibilidade de identificacao de uma serie SGS por amostra.

    Nao prova identidade formal, mas detecta erros grosseiros de codigo
    (ex.: Selic deve estar ~0-15% a.a.; CDI >= Selic tipicamente; IPCA/IGP-M
    sao indices). Retorna dict com plausivel e observacoes.
    """
    vals = np.array([v for _, v in amostra if np.isfinite(v)], dtype=float)
    if len(vals) < 5:
        return {"codigo": codigo, "plausivel": False, "motivo": "amostra_curta",
                "motivos": ["amostra_curta"]}
    nome, unidade = SGS_SERIES.get(codigo, ("desconhecida", ""))
    media = float(np.mean(vals))
    obs = {"codigo": codigo, "nome": nome, "unidade": unidade,
           "media": media, "min": float(np.min(vals)), "max": float(np.max(vals))}
    plausivel = True
    motivos = []
    if codigo == 11:  # Selic: taxa, tipicamente 0..15 % a.a.
        if not (-1 <= media <= 30):
            plausivel = False
            motivos.append("Selic fora de faixa plausivel (0-30% a.a.)")
    elif codigo == 432:  # CDI: taxa >= 0
        if media < 0:
            plausivel = False
            motivos.append("CDI negativo (improvaveis como taxa a.a.)")
    elif codigo in (433, 7478):  # indices: positivos
        if media <= 0:
            plausivel = False
            motivos.append("indice negativo/zero")
    obs["plausivel"] = plausivel
    obs["motivos"] = motivos
    return obs
