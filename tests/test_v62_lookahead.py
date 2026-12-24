"""Testes adversariais de look-ahead (V6.2 ETAPA 6 item 15).

Alterar exclusivamente dados futuros não deve alterar decisões/execuções/patrimônio
passados. Cobre motor, funções causais e orquestração de avaliação.
"""
import copy
import pytest

from core.execution import MotorExecucao, ExecucaoConfig
from core.research.dados import avaliar_estrategia, avaliar_sinal_motor, Candle
from core.research.estrategias_v6 import reversao_estatistica_robusta, momentum_ajustado_risco


def _serie(closes, start="2020-01-01"):
    out = []
    for i, c in enumerate(closes):
        d = f"2020-01-{i+1:02d}"
        out.append((d, c, c + 1, c - 1, c))
    return out


def _sinal_momento(precos, i, **kw):
    if i < 5:
        return 0
    return 1 if precos[i] > precos[i - 5] else -1


def _run_motor(closes, sinais_base):
    cfg = ExecucaoConfig(capital_inicial=100000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0,
                         slippage=0.0, fator_alocacao=0.1, stop_pct=0.0, alvo_pct=0.0)
    class S:
        def __init__(self): self.i = 0
        def __call__(self, t, ts, p):
            v = sinais_base[self.i] if self.i < len(sinais_base) else 0
            self.i += 1
            return v
    series = {"A": _serie(closes)}
    return MotorExecucao(cfg).executar(series, S(), strategy_id="t")


def test_futuros_nao_alteram_passado_motor():
    closes = [100, 101, 102, 101, 103, 104, 105, 104, 103, 102]
    # sinais causais simples: 1 se subiu vs 5 dias antes, senão -1/0
    sinais = []
    for i in range(len(closes)):
        if i < 5:
            sinais.append(0)
        else:
            sinais.append(1 if closes[i] > closes[i - 5] else -1)
    T = 6  # corte: alterar índices > T
    r1 = _run_motor(closes, sinais)
    closes2 = list(closes)
    for j in range(T + 1, len(closes2)):
        closes2[j] *= 3.0  # muda só o futuro
    sinais2 = []
    for i in range(len(closes2)):
        if i < 5:
            sinais2.append(0)
        else:
            sinais2.append(1 if closes2[i] > closes2[i - 5] else -1)
    r2 = _run_motor(closes2, sinais2)
    # patrimônio até T (inclusive) deve ser idêntico
    assert r1.patrimonio_serie[: T + 2] == r2.patrimonio_serie[: T + 2]
    # trades com timestamp <= T devem ser idênticos (preço/qtd/pnl)
    t1 = [t for t in r1.trade_ledger if str(t.timestamp_entrada) <= f"2020-01-{T+1:02d}"]
    t2 = [t for t in r2.trade_ledger if str(t.timestamp_entrada) <= f"2020-01-{T+1:02d}"]
    assert len(t1) == len(t2)
    for a, b in zip(t1, t2):
        assert a.preco_entrada == b.preco_entrada
        assert a.quantidade == b.quantidade


def test_funcao_causal_nao_vê_futuro():
    """Mudar o futuro não altera o sinal em índices passados."""
    precos = [100, 101, 102, 103, 104, 105, 106, 107, 108, 109]
    fut = list(precos)
    for j in range(6, len(fut)):
        fut[j] *= 10.0
    for i in range(0, 6):
        assert reversao_estatistica_robusta(precos, i) == reversao_estatistica_robusta(fut, i)
        assert momentum_ajustado_risco(precos, i) == momentum_ajustado_risco(fut, i)


def test_avaliar_sinal_motor_futuros_nao_alteram_sinais_passados():
    """Sinais registrados até o corte são idênticos quando só o futuro muda."""
    base = [100 + (i % 3) for i in range(60)]
    alt = list(base)
    for j in range(40, len(alt)):
        alt[j] += 500

    def make(candles):
        registro = []
        def sinal_ts(cs, i):
            registro.append(i)
            if i < 10:
                return 0
            return 1 if cs[i].fechamento > cs[i - 10].fechamento else -1
        return sinal_ts, registro

    cfg = ExecucaoConfig(capital_inicial=100000.0, taxa_corretagem=0.003, taxa_emolumentos=0.003,
                         slippage=0.001, fator_alocacao=0.1, stop_pct=0.0, alvo_pct=0.0)
    def candles(vals):
        from datetime import date, timedelta
        d0 = date(2020, 1, 1)
        return [Candle(d0 + timedelta(days=i), vals[i], vals[i] + 1, vals[i] - 1, vals[i]) for i in range(len(vals))]
    s1, reg1 = make(base)
    s2, reg2 = make(alt)
    avaliar_sinal_motor(candles(base), s1, cfg)
    avaliar_sinal_motor(candles(alt), s2, cfg)
    # sinais até o índice 39 (corte) devem ser idênticos; registros têm os mesmos índices
    assert reg1[:40] == reg2[:40]
    # reconstruir sinais: reexecuta com registro de decisões
    dec1, dec2 = [], []
    def s1b(cs, i):
        dec1.append((i, 0 if i < 10 else (1 if cs[i].fechamento > cs[i-10].fechamento else -1)))
        return 0 if i < 10 else (1 if cs[i].fechamento > cs[i-10].fechamento else -1)
    def s2b(cs, i):
        dec2.append((i, 0 if i < 10 else (1 if cs[i].fechamento > cs[i-10].fechamento else -1)))
        return 0 if i < 10 else (1 if cs[i].fechamento > cs[i-10].fechamento else -1)
    avaliar_sinal_motor(candles(base), s1b, cfg)
    avaliar_sinal_motor(candles(alt), s2b, cfg)
    assert [d for d in dec1 if d[0] < 40] == [d for d in dec2 if d[0] < 40]
