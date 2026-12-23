"""Testes para core/research/adaptive.py (V6 — Fase 7)."""
from __future__ import annotations

import numpy as np
import pytest

from core.research.adaptive import AdaptiveStrategyEngine, EstrategiaContextual


def test_estrategia_contextual_registro():
    est = EstrategiaContextual("rsi")
    est.registrar_resultado(0.05, {"regime": "alta"})
    est.registrar_resultado(-0.02, {"regime": "baixa"})
    assert len(est.historico_retornos) == 2
    assert est.desempenho_recente() == (0.05 - 0.02) / 2


def test_estrategia_desempenho_por_contexto():
    est = EstrategiaContextual("rsi")
    est.registrar_resultado(0.10, {"regime": "alta"})
    est.registrar_resultado(0.05, {"regime": "alta"})
    est.registrar_resultado(-0.03, {"regime": "baixa"})
    perf_alta = est.desempenho_por_contexto({"regime": "alta"})
    assert perf_alta > 0
    perf_baixa = est.desempenho_por_contexto({"regime": "baixa"})
    assert perf_baixa < 0


def test_adaptive_engine_init():
    engine = AdaptiveStrategyEngine(["rsi", "macd", "bollinger"])
    assert len(engine.estrategias) == 3
    assert "rsi" in engine.estrategias


def test_calcular_pesos_igual():
    engine = AdaptiveStrategyEngine(["rsi", "macd", "bollinger"])
    pesos = engine.calcular_pesos({}, metodo="igual")
    assert abs(pesos["rsi"] - 1.0 / 3) < 1e-10
    assert abs(sum(pesos.values()) - 1.0) < 1e-10


def test_calcular_pesos_softmax():
    engine = AdaptiveStrategyEngine(["rsi", "macd", "bollinger"])
    # Registrar resultados para rsi ter melhor desempenho
    for _ in range(10):
        engine.registrar_resultado_estrategia("rsi", 0.05, {"regime": "alta"})
        engine.registrar_resultado_estrategia("macd", 0.01, {"regime": "alta"})
        engine.registrar_resultado_estrategia("bollinger", -0.02, {"regime": "alta"})
    pesos = engine.calcular_pesos({"regime": "alta"}, metodo="softmax")
    assert pesos["rsi"] > pesos["macd"]
    assert pesos["rsi"] > pesos["bollinger"]
    assert abs(sum(pesos.values()) - 1.0) < 1e-10


def test_selecionar_estrategia():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    for _ in range(10):
        engine.registrar_resultado_estrategia("rsi", 0.05, {"regime": "alta"})
        engine.registrar_resultado_estrategia("macd", 0.01, {"regime": "alta"})
    sel = engine.selecionar_estrategia({"regime": "alta"})
    assert sel == "rsi"


def test_combinar_sinais():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    for _ in range(10):
        engine.registrar_resultado_estrategia("rsi", 0.05, {"regime": "alta"})
        engine.registrar_resultado_estrategia("macd", 0.05, {"regime": "alta"})
    sinais = {"rsi": 1, "macd": 1}
    sinal = engine.combinar_sinais(sinais, {"regime": "alta"})
    assert sinal == 1


def test_decidir_operar():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    for _ in range(10):
        engine.registrar_resultado_estrategia("rsi", 0.05, {"regime": "alta"})
        engine.registrar_resultado_estrategia("macd", 0.05, {"regime": "alta"})
    sinais = {"rsi": 1, "macd": 1}
    decisao = engine.decidir(sinais, {"regime": "alta"}, expectativa_minima=0.0)
    assert decisao["acao"] == "operar"
    assert decisao["sinal"] == 1


def test_decidir_aguardar():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    sinais = {"rsi": 0, "macd": 0}
    decisao = engine.decidir(sinais, {"regime": "alta"})
    assert decisao["acao"] == "aguardar"
    assert decisao["sinal"] == 0


def test_decidir_rejeitar():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    # Estratégias com desempenho negativo
    for _ in range(10):
        engine.registrar_resultado_estrategia("rsi", -0.05, {"regime": "alta"})
        engine.registrar_resultado_estrategia("macd", -0.05, {"regime": "alta"})
    sinais = {"rsi": 1, "macd": 1}
    decisao = engine.decidir(sinais, {"regime": "alta"}, expectativa_minima=0.01)
    assert decisao["acao"] == "rejeitar"


def test_resumo():
    engine = AdaptiveStrategyEngine(["rsi", "macd"])
    engine.decidir({"rsi": 1, "macd": 0}, {"regime": "alta"})
    resumo = engine.resumo()
    assert resumo["n_estrategias"] == 2
    assert resumo["n_decisoes"] == 1


def test_adaptive_dados_reais():
    from core.research.dados import carregar_candles

    candles = carregar_candles("ITUB4", 2019, 2022)
    engine = AdaptiveStrategyEngine(["momentum", "reversao", "tendencia"])
    # Simular histórico de retornos
    for c in candles[:50]:
        ret = 0.01 if c.fechamento > c.abertura else -0.01
        engine.registrar_resultado_estrategia("momentum", ret, {"regime": "alta"})
        engine.registrar_resultado_estrategia("reversao", -ret * 0.5, {"regime": "alta"})
    sinais = {"momentum": 1, "reversao": -1, "tendencia": 1}
    decisao = engine.decidir(sinais, {"regime": "alta"})
    assert decisao["acao"] in ("operar", "aguardar", "rejeitar")
    assert "pesos" in decisao
