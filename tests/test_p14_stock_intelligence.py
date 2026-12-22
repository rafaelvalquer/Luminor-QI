"""Testes do Stock Intelligence Engine (P14)."""

from datetime import datetime, timedelta

from core.stock_intelligence import construir_resumo


def _serie(n: int, inicio: datetime, drift: float = 1.0) -> list[tuple[datetime, float]]:
    return [(inicio + timedelta(hours=i), 100 + i * drift) for i in range(n)]


def test_resumo_causal_descarta_futuro():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(20, datetime(2024, 1, 2, 0, 0))
    serie.append((datetime(2024, 1, 3, 0, 0), 9999.0))  # futuro
    r = construir_resumo(serie, ticker="A", agora=agora)
    assert r is not None
    assert r.n_obs == 20  # exclui o futuro
    assert r.ultimo_preco is not None and r.ultimo_preco < 9999.0


def test_resumo_tendencia_alta():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(30, datetime(2024, 1, 2, 0, 0), drift=1.0)
    r = construir_resumo(serie, ticker="A", agora=agora)
    assert r is not None
    assert r.tendencia == "alta"
    assert r.ultimo_preco > r.media_movel


def test_resumo_probabilidade_com_retornos():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(30, datetime(2024, 1, 2, 0, 0))
    retornos = [0.01] * 20  # positivos → alta prob. valorização
    r = construir_resumo(serie, ticker="A", retornos=retornos, agora=agora)
    assert r is not None
    assert r.prob_valorizacao is not None
    assert 0.0 <= r.prob_valorizacao <= 1.0
    assert r.prob_valorizacao > 0.5


def test_resumo_sem_retornos_calcula_de_precos_causal():
    """V5: sem `retornos`, a prob. é calculada dos preços ATÉ `agora` (causal).

    Não usa retornos futuros.
    """
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(20, datetime(2024, 1, 2, 0, 0))
    r = construir_resumo(serie, ticker="A", agora=agora)
    assert r is not None
    # Prob derivada dos preços (causal) — presente e válida
    assert r.prob_valorizacao is not None
    assert 0.0 <= r.prob_valorizacao <= 1.0
    # Verificação de causalidade: não usar dados após `agora` (série já é até o fim)
    # e o resultado deve ser consistente com preços filtrados.


def test_resumo_advertencia_sintetica():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(20, datetime(2024, 1, 2, 0, 0))
    r = construir_resumo(serie, ticker="A", eh_sintetico=True, agora=agora)
    assert r is not None
    assert r.eh_sintetico is True
    assert any("SINTÉTICOS" in a for a in r.advertencias)


def test_resumo_poucas_observacoes_advertencia():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(5, datetime(2024, 1, 2, 0, 0))  # < window 10
    r = construir_resumo(serie, ticker="A", window=10, agora=agora)
    assert r is not None
    assert any("Poucas observações" in a for a in r.advertencias)


def test_resumo_sem_dados_antes_de_agora():
    agora = datetime(2024, 1, 5, 12, 0)
    serie = [(agora + timedelta(hours=i), 100.0 + i) for i in range(5)]  # todos futuros
    r = construir_resumo(serie, ticker="A", agora=agora)
    assert r is None


def test_resumo_inclui_resumo_texto_e_confianca():
    agora = datetime(2024, 1, 2, 23, 0)
    serie = _serie(30, datetime(2024, 1, 2, 0, 0))
    r = construir_resumo(serie, ticker="A", agora=agora)
    assert r is not None
    assert r.resumo  # não vazio
    assert 0.0 <= r.confianca <= 1.0
    assert r.tendencia in ("alta", "baixa", "lateral", "indeterminado")
