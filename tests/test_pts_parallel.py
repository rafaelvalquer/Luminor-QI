from __future__ import annotations

import optuna

from scripts.camp_pts_optima import _sugerir_params


def _trial(params: dict) -> optuna.trial.FixedTrial:
    return optuna.trial.FixedTrial(params)


def test_sugerir_params_sma_valido():
    p = _sugerir_params(_trial({"fast": 20, "slow": 50, "adx_lim": 20.0}),
                        "sma_cross_adx")
    assert p == {"fast": 20, "slow": 50, "adx_w": 14, "adx_lim": 20.0}


def test_sugerir_params_sma_invalido():
    assert _sugerir_params(_trial({"fast": 50, "slow": 20, "adx_lim": 20.0}),
                           "sma_cross_adx") is None


def test_sugerir_params_turtle_valido_e_invalido():
    assert _sugerir_params(_trial({"fast": 55, "slow": 10}), "turtle_trading") == {
        "fast": 55, "slow": 10,
    }
    assert _sugerir_params(_trial({"fast": 10, "slow": 20}), "turtle_trading") is None


def test_sugerir_params_breakout_e_donchian():
    assert _sugerir_params(_trial({"fast": 50}), "breakout") == {"fast": 50}
    assert _sugerir_params(_trial({"fast": 50}), "donchian_breakout") == {"fast": 50}
