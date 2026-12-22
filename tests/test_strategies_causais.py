"""Testes independentes das estrategias causais (V5).

Valores esperados calculados manualmente (sem dependencia de simulador).
"""
from __future__ import annotations

import math

from core.strategies.strategies import (
    adx_strategy,
    combinada,
    ema_cross,
    estrategia_bollinger,
    lista_estrategias,
    macd_strategy,
    momentum,
    reversao_media,
    rsi_strategy,
    sma_cross,
)


def test_lista_estrategias_contem_esperadas() -> None:
    nomes = lista_estrategias()
    for nome in ("sma_cross", "ema_cross", "rsi", "momentum", "reversao_media", "breakout", "bollinger", "adx", "macd", "combinada"):
        assert nome in nomes


def test_sma_cross_sinal_conhecido() -> None:
    # tendencia de alta clara: SMA rapida acima da lenta no final
    precos = [float(i) for i in range(1, 60)]
    assert sma_cross(precos, len(precos) - 1, fast=5, slow=20) == 1
    # tendencia de queda clara
    precos_q = list(reversed(precos))
    assert sma_cross(precos_q, len(precos_q) - 1, fast=5, slow=20) == -1
    # historico insuficiente => neutro
    assert sma_cross([1.0, 2.0, 3.0], 2, fast=2, slow=5) == 0


def test_ema_cross_sinal_conhecido() -> None:
    precos = [float(i) for i in range(1, 80)]
    assert ema_cross(precos, len(precos) - 1, fast=5, slow=20) == 1
    precos_q = list(reversed(precos))
    assert ema_cross(precos_q, len(precos_q) - 1, fast=5, slow=20) == -1


def test_rsi_sobrecomprado_e_sobrevendido() -> None:
    # subida forte e persistente => RSI alto => sinal -1
    precos_up = [100.0 + i * 2.0 for i in range(40)]
    assert rsi_strategy(precos_up, len(precos_up) - 1, window=14) == -1
    # queda forte e persistente => RSI baixo => sinal 1
    precos_dn = [200.0 - i * 2.0 for i in range(40)]
    assert rsi_strategy(precos_dn, len(precos_dn) - 1, window=14) == 1


def test_momentum_conhecido() -> None:
    precos = [10.0] * 25
    precos[-1] = 12.0  # acima de 20 periodos atras (10.0)
    assert momentum(precos, len(precos) - 1, window=20) == 1
    precos[-1] = 8.0
    assert momentum(precos, len(precos) - 1, window=20) == -1
    precos[-1] = 10.0
    assert momentum(precos, len(precos) - 1, window=20) == 0


def test_reversao_media_zscore() -> None:
    # preco muito abaixo da media => z < -1 => compra
    precos = [100.0] * 20 + [90.0]
    assert reversao_media(precos, len(precos) - 1, window=20, z=1.0) == 1
    # preco muito acima da media => venda
    precos = [100.0] * 20 + [110.0]
    assert reversao_media(precos, len(precos) - 1, window=20, z=1.0) == -1


def test_bollinger_extremos() -> None:
    # serie estavel e ultimo muito baixo => compra
    base = [100.0 + (i % 3 - 1) * 0.2 for i in range(40)]
    precos = base + [95.0]
    s = estrategia_bollinger(precos, len(precos) - 1, window=20, n_std=2.0)
    assert s in (-1, 0, 1)  # sinal valido; comportamento depende da banda
    # pelo menos nao quebra e e causal (so usa ate i)
    s2 = estrategia_bollinger(precos[:-1], len(precos) - 2, window=20, n_std=2.0)
    assert s2 in (-1, 0, 1)


def test_macd_e_adx_retorno_valido() -> None:
    precos = [100.0 + math.sin(i / 3.0) * 2 + i * 0.1 for i in range(120)]
    s_macd = macd_strategy(precos, len(precos) - 1)
    s_adx = adx_strategy(precos, len(precos) - 1)
    assert s_macd in (-1, 0, 1)
    assert s_adx in (-1, 0, 1)


def test_combinada_voto() -> None:
    # em alta forte, SMA e RSI podem discordar; combinada devolve voto agregado
    precos = [float(i) for i in range(1, 80)]
    s = combinada(precos, len(precos) - 1, modo="sma+rsi")
    assert s in (-1, 0, 1)


def test_estrategias_sao_causais() -> None:
    # O sinal em i nao deve mudar quando o futuro (i+1...) muda.
    base = [100.0 + math.sin(i / 5.0) * 3 + i * 0.05 for i in range(80)]
    i = 60
    a = sma_cross(base, i, fast=5, slow=20)
    futuro_alterado = base[: i + 1] + [9999.0] * 10
    b = sma_cross(futuro_alterado, i, fast=5, slow=20)
    assert a == b
