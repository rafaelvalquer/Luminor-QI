from __future__ import annotations

from datetime import date
from types import SimpleNamespace

import pandas as pd
import pytest

from core.execution.engine import ExecucaoConfig, MotorExecucao
from core.macro import cdi as cdi_mod
from core.macro.cdi import cdi_acumulado, sharpe_excedente
from scripts.camp_pts_nsga2 import _objeto, _retorno_valido
from scripts.camp_pts_optima import _turtle_valido
from scripts.camp_pts_walkforward import split_com_embargo


def test_turtle_regra_entrada_maior_que_saida():
    assert _turtle_valido(20, 10)
    assert _turtle_valido(55, 10)
    assert _turtle_valido(61, 9)
    assert not _turtle_valido(10, 20)
    assert not _turtle_valido(20, 20)


def test_cdi_acumulado_composicao_diaria(monkeypatch):
    idx = pd.bdate_range("2024-01-01", "2024-01-05")
    taxas = pd.Series([0.001] * 5, index=idx)
    monkeypatch.setattr(cdi_mod, "cdi_diario_decimal", lambda ini, fim: taxas)

    acum, dias = cdi_acumulado(2024, 2024)
    assert dias == 5
    assert acum == pytest.approx((1.001 ** 5) - 1.0, rel=1e-12)


def test_cdi_acumulado_aceita_data_para_inicio(monkeypatch):
    idx = pd.bdate_range("2024-01-01", "2024-01-05")
    taxas = pd.Series([0.001] * 5, index=idx)
    monkeypatch.setattr(cdi_mod, "cdi_diario_decimal", lambda ini, fim: taxas)

    acum, dias = cdi_acumulado(date(2024, 1, 1), 2024)
    assert dias == 5
    assert acum == pytest.approx((1.001 ** 5) - 1.0, rel=1e-12)


def test_cdi_acumulado_sem_bfill_antes_do_primeiro_dia(monkeypatch):
    idx = pd.bdate_range("2024-01-02", "2024-01-05")
    taxas = pd.Series([0.001] * 4, index=idx)
    monkeypatch.setattr(cdi_mod, "cdi_diario_decimal", lambda ini, fim: taxas)

    acum, dias = cdi_acumulado(2024, 2024, datas=[pd.Timestamp("2024-01-01"), *idx])
    assert pd.isna(acum)
    assert dias == 4


def test_sharpe_excedente_alinhado_por_data():
    datas = [pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03"), pd.Timestamp("2024-01-04")]
    cdi = pd.Series(0.0, index=datas)
    sharpe = sharpe_excedente([100.0, 101.0, 103.02, 104.0502], datas, cdi, anualizacao=1)
    rets = [0.01, 0.02, 0.01]
    media = sum(rets) / len(rets)
    desvio = (sum((r - media) ** 2 for r in rets) / (len(rets) - 1)) ** 0.5
    assert sharpe == pytest.approx(media / desvio, rel=1e-12)


def test_sharpe_excedente_retorna_zero_quando_faltam_dados():
    assert sharpe_excedente([100.0, 101.0], [], pd.Series(dtype=float)) == 0.0


def test_split_com_embargo_maxima_com_inicio_declarado():
    assert split_com_embargo(2024, 2025, 3) == date(2025, 3, 31)
    assert split_com_embargo(2025, 2026, 3) == date(2026, 3, 31)
    assert split_com_embargo(2023, 2024, 3) == date(2024, 3, 31)
    assert split_com_embargo(2021, 2025, 3) == date(2025, 1, 1)


class _Trial:
    def __init__(self, fast=20, slow=60, adx_lim=25.0):
        self._vals = {"fast": fast, "slow": slow, "adx_lim": adx_lim}

    def suggest_int(self, name, low, high):
        return self._vals[name]

    def suggest_float(self, name, low, high):
        return self._vals[name]


def _sol(retorno):
    return SimpleNamespace(
        patrimonio_serie=[100.0, 101.0, 102.0],
        datas_serie=[pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03")],
        custos_total=0.0,
        turnover=0.0,
        max_drawdown=0.0,
    )


def _cdi_teste():
    return pd.Series(0.0, index=[pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03")])


def test_objeto_retorna_sentinel_quando_execucao_falha(monkeypatch):
    monkeypatch.setattr(
        "scripts.camp_pts_nsga2._executar_full",
        lambda *a, **k: {"status": "falha", "retorno": None},
    )
    obj = _objeto("sma_cross_adx", {}, [], ExecucaoConfig(), 0.10, _cdi_teste())
    assert obj(_Trial()) == [-1e3] * 6


def test_objeto_sentinel_quando_meio_falha(monkeypatch):
    respostas = iter([
        {"status": "ok", "retorno": 0.10, "sol": _sol(0.10)},
        {"status": "falha", "retorno": None},
    ])
    monkeypatch.setattr(
        "scripts.camp_pts_nsga2._executar_full",
        lambda *a, **k: next(respostas),
    )
    obj = _objeto("sma_cross_adx", {}, [object(), object()], ExecucaoConfig(), 0.10, _cdi_teste())
    assert obj(_Trial()) == [-1e3] * 6


def test_retorno_valido_distingui_zero_ops_de_falha():
    ok = {"status": "ok", "retorno": 0.10, "sol": object()}
    zero = {"status": "zero_ops", "retorno": 0.0, "sol": object()}
    falha = {"status": "falha", "retorno": None, "sol": None}
    assert _retorno_valido(ok) == (0.10, ok["sol"])
    assert _retorno_valido(zero) == (0.0, zero["sol"])
    assert _retorno_valido(falha) == (None, None)


def test_objeto_zero_ops_em_meio_nao_e_sentinel(monkeypatch):
    respostas = iter([
        {"status": "ok", "retorno": 0.10, "sol": _sol(0.10)},
        {"status": "zero_ops", "retorno": 0.0, "sol": _sol(0.0)},
        {"status": "ok", "retorno": 0.05, "sol": _sol(0.05)},
    ])
    monkeypatch.setattr(
        "scripts.camp_pts_nsga2._executar_full",
        lambda *a, **k: next(respostas),
    )
    obj = _objeto("sma_cross_adx", {}, [object(), object()], ExecucaoConfig(), 0.10, _cdi_teste())
    vals = obj(_Trial())
    assert vals[5] == pytest.approx(0.0)


def test_objeto_maximiza_pior_subperiodo(monkeypatch):
    respostas = iter([
        {"status": "ok", "retorno": 0.10, "sol": _sol(0.10)},
        {"status": "ok", "retorno": 0.05, "sol": _sol(0.05)},
        {"status": "ok", "retorno": -0.02, "sol": _sol(-0.02)},
    ])
    monkeypatch.setattr(
        "scripts.camp_pts_nsga2._executar_full",
        lambda *a, **k: next(respostas),
    )
    obj = _objeto("sma_cross_adx", {}, [object(), object()], ExecucaoConfig(), 0.10, _cdi_teste())
    vals = obj(_Trial())
    assert len(vals) == 6
    assert vals[0] == pytest.approx(0.0)
    assert vals[5] == pytest.approx(-0.02)


def test_motor_sem_ordens_antes_de_data_inicio():
    datas = pd.bdate_range("2024-01-01", periods=30)
    ser = []
    for i, ts in enumerate(datas):
        fe = 100.0 + i * 0.5
        ser.append((ts, fe, fe + 1.0, fe - 1.0, fe))

    ini = datas[10]
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0,
        taxa_emolumentos=0.0,
        slippage=0.0,
        fator_alocacao=0.20,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
        data_inicio=ini,
    )
    res = MotorExecucao(cfg).executar({"AAA": ser}, lambda t, ts, p: 1, strategy_id="teste")

    assert len(res.ordens) > 0
    assert all(o.timestamp >= ini for o in res.ordens)