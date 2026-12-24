"""Testes de macro (cliente BCB) e regimes causais (V7 Fase 2)."""
import numpy as np
import pytest

from core.macro import client as mc
from core.macro.regimes import regimes_causais


def test_limiacao_vintages_e_series():
    assert "vintage" in mc.limiacao_vintages().lower() or "vintages" in mc.limiacao_vintages().lower()
    assert 11 in mc.SERIES and 432 in mc.SERIES


def test_fetch_sgs_chunked(monkeypatch):
    """fetch_sgs agrega por ano (chunk) e parseia datas/valores."""
    # monta payload fictício por ano
    def fake_url(serie, ai, af):
        return f"https://fake/sgs/{serie}/{ai}.json"
    class Resp:
        def __init__(self, data): self._d = data
        def read(self): return self._d
        def __enter__(self): return self
        def __exit__(self, *a): return False
    def fake_urlopen(req, timeout=30):
        import re
        m = re.search(r"/(\d{4})\.json$", req.full_url)
        ano = int(m.group(1))
        data = [{"data": "01/01/2020", "valor": "1.5"}]
        return Resp(__import__("json").dumps(data).encode())
    monkeypatch.setattr(mc, "_url", fake_url)
    monkeypatch.setattr(mc.urllib.request, "urlopen", fake_urlopen)
    # CACHE_DIR temp para não escrever no repo
    import tempfile, os
    monkeypatch.setattr(mc, "CACHE_DIR", tempfile.mkdtemp())
    # força não usar cache de anos existentes
    d = mc.fetch_sgs(999, 2019, 2020)
    assert len(d) == 2
    assert all(isinstance(x[0], __import__("datetime").date) for x in d)
    assert all(abs(x[1] - 1.5) < 1e-9 for x in d)


def test_regimes_causais_nao_usa_futuro():
    """Adicionar linhas futuras não altera probabilidades passadas."""
    n = 300
    rng = np.random.default_rng(0)
    f1 = 0.05 + 0.02 * np.sin(np.arange(n) / 30) + rng.standard_normal(n) * 0.01
    f2 = np.abs(rng.standard_normal(n)) * 0.01
    X = np.column_stack([f1, f2])
    datas = [__import__("datetime").date(2015, 1, 1) + __import__("datetime").timedelta(days=i) for i in range(n)]
    _, probs1, _ = regimes_causais(datas, X, min_train=60, reajuste=60, n_states=2)
    # estende com futuro (ruído diferente)
    Xf = np.column_stack([
        np.concatenate([f1, rng.standard_normal(200) * 0.01 + 0.5]),
        np.concatenate([f2, np.abs(rng.standard_normal(200)) * 0.01]),
    ])
    datas2 = datas + [datas[-1] + __import__("datetime").timedelta(days=i) for i in range(1, 201)]
    _, probs2, _ = regimes_causais(datas2, Xf, min_train=60, reajuste=60, n_states=2)
    assert np.allclose(probs1, probs2[:n], atol=1e-6)
