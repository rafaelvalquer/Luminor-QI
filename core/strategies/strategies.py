"""Estratégias quantitativas causais (V5) sobre o motor de execução compartilhado.

Cada estratégia é `sinal(precos, i, **params) -> int` CAUSAL (usa apenas preços
até i, inclusive), retornando 1 (compra), -1 (venda) ou 0 (neutro). O
MotorExecucao executa com defasagem t+1, custos reais, stops/alvos/gaps e
mark-to-market. Usa close como proxy OHLC quando não há OHLC (sinal por close).

Estratégias: SMA/EMA cross, RSI, Momentum, Reversão à média, Rompimento,
Bollinger, ADX, MACD, combinada.
"""
from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

from core.technical_engine.indicators import adx, atr, ema, macd, rsi, sma
from core.technical_engine.indicators import bollinger as _bollinger_ind


def _last(arr: np.ndarray) -> float | None:
    if arr is None or len(arr) == 0:
        return None
    v = float(arr[-1])
    return v if math.isfinite(v) else None


def _sma_series(precos: Sequence[float], window: int) -> np.ndarray | None:
    if len(precos) < window:
        return None
    return sma(np.asarray(precos, dtype=float), window=window)


# --- Estratégias (causais, ate i) ---
def sma_cross(precos: Sequence[float], i: int, fast: int = 10, slow: int = 30) -> int:
    if i < slow:
        return 0
    janela = precos[: i + 1]
    f_arr = _sma_series(janela, fast)
    s_arr = _sma_series(janela, slow)
    f = _last(f_arr) if f_arr is not None else None
    s = _last(s_arr) if s_arr is not None else None
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def ema_cross(precos: Sequence[float], i: int, fast: int = 12, slow: int = 26) -> int:
    if i < slow:
        return 0
    f = _last(ema(np.asarray(precos[: i + 1], dtype=float), window=fast))
    s = _last(ema(np.asarray(precos[: i + 1], dtype=float), window=slow))
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def rsi_strategy(precos: Sequence[float], i: int, window: int = 14, sobrelustro: float = 70.0,
                 subvendido: float = 30.0) -> int:
    if i < window:
        return 0
    r = _last(rsi(np.asarray(precos[: i + 1], dtype=float), window=window))
    if r is None:
        return 0
    if r >= sobrelustro:
        return -1
    if r <= subvendido:
        return 1
    return 0


def momentum(precos: Sequence[float], i: int, window: int = 20) -> int:
    if i < window:
        return 0
    base = precos[i - window]
    if base <= 0:
        return 0
    return 1 if precos[i] > base else (-1 if precos[i] < base else 0)


def reversao_media(precos: Sequence[float], i: int, window: int = 20, z: float = 1.0) -> int:
    if i < window:
        return 0
    janela = precos[i - window + 1 : i + 1]
    media = sum(janela) / len(janela)
    var = sum((x - media) ** 2 for x in janela) / len(janela)
    desvio = math.sqrt(var)
    if desvio <= 0:
        return 0
    zscore = (precos[i] - media) / desvio
    if zscore < -z:
        return 1
    if zscore > z:
        return -1
    return 0


def breakout(precos: Sequence[float], i: int, window: int = 20, atr_mult: float = 2.0) -> int:
    if i < window:
        return 0
    anterior = precos[i - window : i]
    alto = max(anterior)
    baixo = min(anterior)
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        a = _last(atr(arr, arr, arr, window=14))
    except Exception:
        a = None
    limiar = atr_mult * (a if a is not None else 0.0)
    if precos[i] > alto + limiar:
        return 1
    if precos[i] < baixo - limiar:
        return -1
    return 0


def estrategia_bollinger(precos: Sequence[float], i: int, window: int = 20, n_std: float = 2.0) -> int:
    if i < window:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        medio, superior, inferior = _bollinger_ind(arr, arr, arr, window=window, num_std=n_std)
        mu, up, lo = _last(medio), _last(superior), _last(inferior)
    except Exception:
        return 0
    if mu is None or up is None or lo is None:
        return 0
    if precos[i] <= lo:
        return 1
    if precos[i] >= up:
        return -1
    return 0


def adx_strategy(precos: Sequence[float], i: int, window: int = 14, limiar: float = 25.0,
                 high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    if i < max(window, 26) + 2:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    if high is not None and low is not None:
        highs = np.asarray(high[: i + 1], dtype=float)
        lows = np.asarray(low[: i + 1], dtype=float)
    else:
        highs = arr
        lows = arr
    try:
        a = _last(adx(highs, lows, arr, window=window))
    except Exception:
        return 0
    if a is None:
        return 0
    if a < limiar:
        return 0  # sem tendencia forte
    # direcao: EMA rapida vs lenta
    f = _last(ema(arr, window=12))
    s = _last(ema(arr, window=26))
    if f is None or s is None:
        return 0
    return 1 if f > s else (-1 if f < s else 0)


def macd_strategy(precos: Sequence[float], i: int, fast: int = 12, slow: int = 26,
                  sinal: int = 9) -> int:
    if i < slow + sinal:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        linha, sinal_lin, _hist = macd(arr, fast=fast, slow=slow, signal=sinal)
        linha_val, sinal_val = _last(linha), _last(sinal_lin)
    except Exception:
        return 0
    if linha_val is None or sinal_val is None:
        return 0
    if linha_val > sinal_val:
        return 1
    if linha_val < sinal_val:
        return -1
    return 0


def combinada(precos: Sequence[float], i: int, modo: str = "sma+rsi") -> int:
    """Combinacao simples: voto de SMA cross + RSI (ou MACD)."""
    if modo == "sma+rsi":
        a = sma_cross(precos, i, 10, 30)
        b = rsi_strategy(precos, i, 14, 70.0, 30.0)
    elif modo == "macd+rsi":
        a = macd_strategy(precos, i)
        b = rsi_strategy(precos, i, 14, 70.0, 30.0)
    else:
        return 0
    voto = a + b
    return 1 if voto > 0 else (-1 if voto < 0 else 0)


# --- Donchian Channel Breakout (OHLC real) ---
def donchian_breakout(precos: Sequence[float], i: int, window: int = 20,
                      high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """Rompimento do canal Donchian (maxima/minima de N periodos anteriores)."""
    if i < window:
        return 0
    if high is not None and low is not None:
        highs = np.asarray(high[: i], dtype=float)  # exclui candle atual
        lows = np.asarray(low[: i], dtype=float)
    else:
        arr = np.asarray(precos[: i], dtype=float)
        highs = arr
        lows = arr
    if len(highs) < window:
        return 0
    hi = np.max(highs[-window:])
    lo = np.min(lows[-window:])
    close = float(precos[i]) if not isinstance(precos, np.ndarray) else float(precos[i])
    close = float(np.asarray(precos, dtype=float)[i])
    if close > hi:
        return 1
    if close < lo:
        return -1
    return 0


# --- Supertrend (TradingView oficial, bandas persistentes + estado) ---
def supertrend(precos: Sequence[float], i: int, window: int = 10, mult: float = 3.0,
               high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """Supertrend tradicional com bandas persistentes e estado de tendencia.

    Referencia: TradingView Supertrend.
    """
    if i < window + 1:
        return 0
    closes = np.asarray(precos[: i + 1], dtype=float)
    if high is not None and low is not None:
        highs = np.asarray(high[: i + 1], dtype=float)
        lows = np.asarray(low[: i + 1], dtype=float)
    else:
        highs = closes
        lows = closes
    n = len(closes)
    # True Range
    tr = np.zeros(n)
    tr[0] = highs[0] - lows[0]
    for j in range(1, n):
        tr[j] = max(highs[j] - lows[j], abs(highs[j] - closes[j - 1]), abs(lows[j] - closes[j - 1]))
    # ATR Wilder
    atr_arr = np.full(n, np.nan)
    atr_arr[window - 1] = np.mean(tr[:window])
    for j in range(window, n):
        atr_arr[j] = (atr_arr[j - 1] * (window - 1) + tr[j]) / window

    # bandas basicas
    hl2 = (highs + lows) / 2.0
    basic_upper = hl2 + mult * atr_arr
    basic_lower = hl2 - mult * atr_arr

    # bandas finais persistentes
    final_upper = np.full(n, np.nan)
    final_lower = np.full(n, np.nan)
    st = np.full(n, np.nan)  # supertrend
    for j in range(window, n):
        if j == window:
            final_upper[j] = basic_upper[j]
            final_lower[j] = basic_lower[j]
        else:
            # final upper
            if basic_upper[j] < final_upper[j - 1] or closes[j - 1] > final_upper[j - 1]:
                final_upper[j] = basic_upper[j]
            else:
                final_upper[j] = final_upper[j - 1]
            # final lower
            if basic_lower[j] > final_lower[j - 1] or closes[j - 1] < final_lower[j - 1]:
                final_lower[j] = basic_lower[j]
            else:
                final_lower[j] = final_lower[j - 1]
        # supertrend state
        if j == window:
            st[j] = final_upper[j] if closes[j] <= final_upper[j] else final_lower[j]
        else:
            if st[j - 1] == final_upper[j - 1] and closes[j] <= final_upper[j]:
                st[j] = final_upper[j]
            elif st[j - 1] == final_upper[j - 1] and closes[j] > final_upper[j]:
                st[j] = final_lower[j]
            elif st[j - 1] == final_lower[j - 1] and closes[j] >= final_lower[j]:
                st[j] = final_lower[j]
            elif st[j - 1] == final_lower[j - 1] and closes[j] < final_lower[j]:
                st[j] = final_upper[j]
            else:
                st[j] = st[j - 1]

    # sinal: 1 se close > supertrend (tendencia de alta), -1 se close < supertrend
    if not math.isfinite(st[-1]):
        return 0
    if closes[-1] > st[-1]:
        return 1
    if closes[-1] < st[-1]:
        return -1
    return 0


# --- Turtle Trading (Donchian 20/55 + ATR sizing) ---
def turtle_trading(precos: Sequence[float], i: int, entry_w: int = 20, exit_w: int = 10,
                   high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """Turtle Trading: entrada no rompimento de N periodos, saida no rompimento contrário."""
    if i < entry_w:
        return 0
    if high is not None and low is not None:
        highs = np.asarray(high[: i], dtype=float)
        lows = np.asarray(low[: i], dtype=float)
    else:
        arr = np.asarray(precos[: i], dtype=float)
        highs = arr
        lows = arr
    if len(highs) < entry_w:
        return 0
    entry_hi = np.max(highs[-entry_w:])
    entry_lo = np.min(lows[-entry_w:])
    close = float(np.asarray(precos, dtype=float)[i])
    if close > entry_hi:
        return 1
    if close < entry_lo:
        return -1
    # exit signal
    if i >= exit_w and len(highs) >= exit_w:
        exit_hi = np.max(highs[-exit_w:])
        exit_lo = np.min(lows[-exit_w:])
        if close <= exit_lo:
            return -1
        if close >= exit_hi:
            return 1
    return 0


# --- Median Crossover (confirmed) ---
def median_cross(precos: Sequence[float], i: int, fast: int = 9, slow: int = 21) -> int:
    """Cruzamento confirmado de mediana movel."""
    from core.technical_engine.indicators import median_ma
    if i < slow + 1:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    f = median_ma(arr, fast)
    s = median_ma(arr, slow)
    if len(f) < 2 or len(s) < 2:
        return 0
    f_prev, f_curr = float(f[-2]), float(f[-1])
    s_prev, s_curr = float(s[-2]), float(s[-1])
    if not (math.isfinite(f_prev) and math.isfinite(f_curr) and math.isfinite(s_prev) and math.isfinite(s_curr)):
        return 0
    # compra confirmada
    if f_prev <= s_prev and f_curr > s_curr:
        return 1
    # venda confirmada
    if f_prev >= s_prev and f_curr < s_curr:
        return -1
    return 0


# --- Pullback EMA 21 ---
def pullback_ema21(precos: Sequence[float], i: int) -> int:
    """Pullback na EMA 21 em tendencia de alta (preco acima da EMA 50)."""
    if i < 50:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    ema21 = ema(arr, 21)
    ema50 = ema(arr, 50)
    if len(ema21) == 0 or len(ema50) == 0:
        return 0
    e21, e50 = float(ema21[-1]), float(ema50[-1])
    close = arr[-1]
    if not (math.isfinite(e21) and math.isfinite(e50)):
        return 0
    # tendencia de alta: close > ema50
    if close > e50:
        # pullback: close tocou ema21 (dentro de 1%)
        if abs(close - e21) / e21 < 0.01:
            return 1
    # tendencia de baixa: close < ema50
    if close < e50:
        if abs(close - e21) / e21 < 0.01:
            return -1
    return 0


# --- Filtros profissionais (P2-13) ---
# Retornam True se o filtro estiver ativo (permitindo operacao), False caso contrario.
# Usados como condicao adicional sobre o sinal base.

def filtro_ema200(precos: Sequence[float], i: int, window: int = 200) -> bool:
    """Filtro de tendencia: so opera se close acima da EMA 200 (alta) ou abaixo (baixa)."""
    if i < window:
        return False
    arr = np.asarray(precos[: i + 1], dtype=float)
    ema200 = ema(arr, window)
    if len(ema200) == 0:
        return False
    e = float(ema200[-1])
    c = float(arr[-1])
    if not (math.isfinite(e) and math.isfinite(c)):
        return False
    return c > e  # apenas compras em tendencia de alta


def filtro_adx(precos: Sequence[float], i: int, window: int = 14, limiar: float = 25.0,
               high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> bool:
    """Filtro de forca de tendencia: opera apenas se ADX >= limiar (tendencia forte)."""
    from core.technical_engine.indicators import adx
    if i < window + 1:
        return False
    arr = np.asarray(precos[: i + 1], dtype=float)
    if high is not None and low is not None:
        highs = np.asarray(high[: i + 1], dtype=float)
        lows = np.asarray(low[: i + 1], dtype=float)
    else:
        highs = arr
        lows = arr
    adx_arr = adx(highs, lows, arr, window=window)
    if len(adx_arr) == 0:
        return False
    a = float(adx_arr[-1])
    return math.isfinite(a) and a >= limiar


def filtro_volume_relativo(volume: Sequence[float], i: int, window: int = 20, limiar: float = 1.0) -> bool:
    """Filtro de volume: opera apenas se volume atual > media * limiar."""
    if i < window:
        return False
    vol = np.asarray(volume[: i + 1], dtype=float)
    media = np.mean(vol[-window:])
    if media <= 0:
        return False
    return float(vol[-1]) > media * limiar


def filtro_inclinacao_media(precos: Sequence[float], i: int, window: int = 50, lookback: int = 5) -> bool:
    """Filtro de inclinacao: media longa tem inclinacao positiva (alta) ou negativa (baixa)."""
    if i < window + lookback:
        return False
    arr = np.asarray(precos[: i + 1], dtype=float)
    ma = sma(arr, window)
    if len(ma) < 2:
        return False
    return float(ma[-1]) > float(ma[-1 - lookback])


def aplicar_filtro(sinal_base: int, filtro_ativo: bool, direcao: int = 0) -> int:
    """Aplica filtro sobre sinal base.

    direcao: 1 = so permite compras, -1 = so permite vendas, 0 = ambos.
    Se filtro nao estiver ativo, retorna 0 (sem operacao).
    """
    if not filtro_ativo:
        return 0
    if direcao == 1:
        return 1 if sinal_base > 0 else 0
    if direcao == -1:
        return -1 if sinal_base < 0 else 0
    return sinal_base


# Estrategias com filtro EMA 200 (apenas compras em tendencia de alta)
def sma_cross_ema200(precos: Sequence[float], i: int, fast: int = 10, slow: int = 30, ema_w: int = 200) -> int:
    s = sma_cross(precos, i, fast=fast, slow=slow)
    if s == 0:
        return 0
    f = filtro_ema200(precos, i, window=ema_w)
    return aplicar_filtro(s, f, direcao=1)


def sma_cross_adx(precos: Sequence[float], i: int, fast: int = 10, slow: int = 30, adx_w: int = 14, adx_lim: float = 25.0,
                  high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    s = sma_cross(precos, i, fast=fast, slow=slow)
    if s == 0:
        return 0
    f = filtro_adx(precos, i, window=adx_w, limiar=adx_lim, high=high, low=low)
    return aplicar_filtro(s, f)


# --- Registro de estrategias base ---
ESTRATEGIAS: dict[str, Callable[..., int]] = {
    "sma_cross": sma_cross,
    "ema_cross": ema_cross,
    "rsi": rsi_strategy,
    "momentum": momentum,
    "reversao_media": reversao_media,
    "breakout": breakout,
    "bollinger": estrategia_bollinger,
    "adx": adx_strategy,
    "macd": macd_strategy,
    "combinada": combinada,
    "donchian_breakout": donchian_breakout,
    "supertrend": supertrend,
    "turtle_trading": turtle_trading,
    "median_cross": median_cross,
    "pullback_ema21": pullback_ema21,
}

# --- Registro de estrategias com filtros ---
ESTRATEGIAS.update({
    "sma_cross_ema200": sma_cross_ema200,
    "sma_cross_adx": sma_cross_adx,
})


# --- Estrategias hibridas (P5-22) ---
# Combinam sinais de entrada com filtros de regime e gestao de posicao.

def hybrid_a(precos: Sequence[float], i: int,
             fast: int = 9, slow: int = 21, ema200_w: int = 200,
             adx_w: int = 14, adx_lim: float = 25.0,
             high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """HYBRID-A: EMA cruzamento + EMA 200 (tendencia) + ADX (forca).

    Compra: EMA curta cruzou acima da longa EMA close > EMA 200 E ADX >= limiar.
    Venda: EMA cruzou abaixo OU close < EMA 200 OU ADX < limiar.
    Preserva sinais de saida: nao bloqueia vendas por filtros de entrada.
    """
    s = ema_cross(precos, i, fast=fast, slow=slow)
    # Sinal de saida do cruzamento de EMA tem prioridade
    if s == -1:
        return -1
    # Compra apenas se todas as condicoes de entrada estao ativas
    if s == 1:
        if filtro_ema200(precos, i, window=ema200_w) and filtro_adx(precos, i, window=adx_w, limiar=adx_lim, high=high, low=low):
            return 1
        return 0  # sinal de compra bloqueado pelo filtro, mas nao vende
    # s == 0: sem cruzamento, mas pode precisar sair se filtro inativo
    if not filtro_ema200(precos, i, window=ema200_w):
        return -1  # fecha posicao se saiu da tendencia de alta
    if not filtro_adx(precos, i, window=adx_w, limiar=adx_lim, high=high, low=low):
        return -1  # fecha posicao se tendencia perdeu forca
    return 0


def hybrid_b(precos: Sequence[float], i: int,
             st_w: int = 10, st_mult: float = 3.0,
             vol_window: int = 20, vol_limiar: float = 1.0,
             high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """HYBRID-B: Supertrend + filtro de volatilidade (proxy de volume).

    Opera sinal do Supertrend apenas quando volatilidade recente esta acima da media.
    Sinal de saida do Supertrend sempre preservado.
    """
    s = supertrend(precos, i, window=st_w, mult=st_mult, high=high, low=low)
    # Sinal de saida do Supertrend sempre preservado
    if s == -1:
        return -1
    if i < vol_window:
        return 0
    arr = np.asarray(precos[: i + 1], dtype=float)
    rets = np.diff(arr) / arr[:-1]
    vol_recent = np.std(rets[-vol_window:])
    vol_media = np.std(rets[-vol_window * 2:-vol_window]) if len(rets) >= vol_window * 2 else vol_recent
    if vol_media <= 0 or vol_recent <= vol_media * vol_limiar:
        return 0  # filtro inativo: nao compra, mas nao vende (saida ja tratada acima)
    return s


def hybrid_c(precos: Sequence[float], i: int,
             fast: int = 9, slow: int = 21,
             trend_w: int = 50) -> int:
    """HYBRID-C: Mediana cruzamento + inclinacao da media longa.

    Compra: mediana cruzou acima E media longa inclinada para cima.
    Venda: mediana cruzou abaixo OU media longa inclinada para baixo.
    Preserva sinais de saida.
    """
    s = median_cross(precos, i, fast=fast, slow=slow)
    if s == -1:
        return -1
    if s == 1:
        if filtro_inclinacao_media(precos, i, window=trend_w, lookback=5):
            return 1
        return 0
    # s == 0: sem cruzamento, mas sair se tendencia inverteu
    if not filtro_inclinacao_media(precos, i, window=trend_w, lookback=5):
        return -1
    return 0


# Registro de estrategias hibridas
ESTRATEGIAS.update({
    "hybrid_a": hybrid_a,
    "hybrid_b": hybrid_b,
    "hybrid_c": hybrid_c,
})


def lista_estrategias() -> list[str]:
    return list(ESTRATEGIAS)


# --- Estrategias condicionadas ao regime (P5-21) ---
# Ideia central: ficar em CDI (sinal 0) quando nao ha vantagem estatistica.
# So operar quando o regime de mercado favorece a estrategia.

def _classificar_regime(precos: Sequence[float], i: int, adx_w: int = 14,
                         vol_w: int = 20, adx_trend: float = 25.0,
                         adx_lateral: float = 15.0) -> str:
    """Classifica o regime de mercado: 'tendencia', 'lateral' ou 'incerto'.

    - 'tendencia': ADX alto (tendencia forte) -> usar estrategias de seguimento
    - 'lateral': ADX baixo (mercado sem direcao) -> usar reversao a media
    - 'incerto': ADX intermediario ou volatilidade alta -> ficar em CDI
    """
    if i < max(adx_w, vol_w) + 2:
        return "incerto"
    arr = np.asarray(precos[: i + 1], dtype=float)
    try:
        adx_arr = adx(arr, arr, arr, window=adx_w)
        a = float(adx_arr[-1]) if len(adx_arr) > 0 else 0.0
    except Exception:
        return "incerto"
    if not math.isfinite(a):
        return "incerto"
    # Volatilidade recente
    rets = np.diff(arr) / arr[:-1]
    if len(rets) < vol_w:
        return "incerto"
    vol_recent = float(np.std(rets[-vol_w:]))
    vol_media = float(np.std(rets[-vol_w * 2:-vol_w])) if len(rets) >= vol_w * 2 else vol_recent
    if vol_media > 0 and vol_recent > vol_media * 1.5:
        # Volatilidade muito alta: incerto
        return "incerto"
    if a >= adx_trend:
        return "tendencia"
    if a <= adx_lateral:
        return "lateral"
    return "incerto"


def regime_turtle(precos: Sequence[float], i: int,
                  entry_w: int = 20, exit_w: int = 10,
                  adx_w: int = 14, adx_trend: float = 25.0,
                  high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """Turtle Trading apenas em regime de tendencia (ADX alto).

    Em regime lateral ou incerto: retorna 0 (ficar em CDI).
    """
    regime = _classificar_regime(precos, i, adx_w=adx_w, adx_trend=adx_trend)
    if regime != "tendencia":
        return 0
    return turtle_trading(precos, i, entry_w=entry_w, exit_w=exit_w,
                          high=high, low=low)


def regime_reversao(precos: Sequence[float], i: int,
                    window: int = 20,
                    adx_w: int = 14, adx_lateral: float = 15.0) -> int:
    """Reversao a media apenas em regime lateral (ADX baixo).

    Em regime de tendencia ou incerto: retorna 0 (ficar em CDI).
    """
    regime = _classificar_regime(precos, i, adx_w=adx_w, adx_lateral=adx_lateral)
    if regime != "lateral":
        return 0
    return reversao_media(precos, i, window=window)


def regime_adaptativo(precos: Sequence[float], i: int,
                      # Turtle params
                      t_entry_w: int = 20, t_exit_w: int = 10,
                      # Reversao params
                      r_window: int = 20,
                      # Regime params
                      adx_w: int = 14, adx_trend: float = 25.0,
                      adx_lateral: float = 15.0,
                      high: Sequence[float] | None = None, low: Sequence[float] | None = None) -> int:
    """Estrategia adaptativa por regime.

    - Regime de tendencia (ADX >= adx_trend): Turtle Trading
    - Regime lateral (ADX <= adx_lateral): Reversao a media
    - Regime incerto: ficar em CDI (sinal 0)

    Nao opera simplesmente porque nao ha sinal de cruzamento; so opera
    quando o regime de mercado e favoravel.
    """
    regime = _classificar_regime(precos, i, adx_w=adx_w,
                                 adx_trend=adx_trend, adx_lateral=adx_lateral)
    if regime == "tendencia":
        return turtle_trading(precos, i, entry_w=t_entry_w, exit_w=t_exit_w,
                              high=high, low=low)
    if regime == "lateral":
        return reversao_media(precos, i, window=r_window)
    return 0  # incerto: ficar em CDI


# Registro de estrategias condicionadas ao regime
ESTRATEGIAS.update({
    "regime_turtle": regime_turtle,
    "regime_reversao": regime_reversao,
    "regime_adaptativo": regime_adaptativo,
})


__all__ = [
    "sma_cross", "ema_cross", "rsi_strategy", "momentum", "reversao_media",
    "breakout", "estrategia_bollinger", "adx_strategy", "macd_strategy", "combinada",
    "donchian_breakout", "supertrend", "turtle_trading", "median_cross", "pullback_ema21",
    "sma_cross_ema200", "sma_cross_adx",
    "hybrid_a", "hybrid_b", "hybrid_c",
    "regime_turtle", "regime_reversao", "regime_adaptativo",
    "filtro_ema200", "filtro_adx", "filtro_volume_relativo", "filtro_inclinacao_media",
    "aplicar_filtro",
    "ESTRATEGIAS", "lista_estrategias",
]
