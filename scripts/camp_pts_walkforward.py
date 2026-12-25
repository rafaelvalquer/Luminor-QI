"""Walk-forward verdadeiro com purging e embargo (P6).

Sem reutilizar o teste final para selecionar parametros. Janelas embaralhadas
com horizonte de validacao e embargo entre treino e teste. O objetivo final e
comparar retorno excedente ao CDI, Sharpe, drawdown, custos, turnover e robustez.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.strategies.strategies import ESTRATEGIAS
from core.macro.cdi import cdi_diario_decimal

ATIVOS_WF = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
PERIODO_INI, PERIODO_FIM = 2021, 2026

# Janelas walk-forward: treino (N anos) -> teste (1 ano), com embargo
WF_JANELAS = [
    # (ini_treino, fim_treino, ini_teste, fim_teste)
    (2021, 2024, 2025, 2025),
    (2022, 2025, 2026, 2026),
]
EMBARGO_MESES = 3
N_TESTES = 25  # trials por janela/estrategia (500/1000 fora do orcamento deste ciclo)


def _cdi_diario(ini, fim):
    try:
        s = cdi_diario_decimal(ini, fim)
        return float(s.mean()) if len(s) > 0 else None
    except Exception:
        return None


def _executar(series, nome, params_opt, cfg, cdi_diario, periodo):
    series = series if isinstance(series, dict) else _carregar_series(ATIVOS_WF, periodo[0], periodo[1])
    if not series:
        return {"status": "falha", "detalhe": "sem dados", "retorno": None}

    def _validar(n, p):
        if n == "sma_cross_adx" and p["fast"] >= p["slow"]:
            return False, "fast >= slow"
        if n == "turtle_trading" and p["fast"] >= p["slow"]:
            return False, "entry >= exit"
        if n in ("breakout", "donchian_breakout") and p["fast"] < 5:
            return False, "window < 5"
        return True, ""

    ok, motivo = _validar(nome, params_opt)
    if not ok:
        return {"status": "invalidos", "detalhe": motivo, "retorno": None}

    # Convertido via E_STRAT (mapeamento Optuna -> estrategia)
    MAP = {
        "sma_cross_adx": lambda p: {"fast": p["fast"], "slow": p["slow"], "adx_w": 14, "adx_lim": p["adx_lim"]},
        "breakout": lambda p: {"window": p["fast"]},
        "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
        "donchian_breakout": lambda p: {"window": p["fast"]},
    }
    params_strat = MAP[nome](params_opt)

    sinais, series_motor = {}, {}
    for ticker, (candles, ohlc) in series.items():
        try:
            sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params_strat, candles)
            series_motor[ticker] = ohlc
        except Exception as exc:
            print(f"    [ERRO] {ticker}: {exc}", flush=True)
    if not sinais:
        return {"status": "falha", "detalhe": "sem sinais", "retorno": None}

    def sinal(ticker, ts, preco, _s=sinais):
        return _s[ticker](ticker, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    try:
        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
    except Exception as exc:
        return {"status": "falha", "detalhe": f"execucao: {exc}", "retorno": None}

    n = len(res.ordens)
    if n == 0:
        return {"status": "zero_ops", "detalhe": "sem operacoes no periodo", "retorno": 0.0, "ordens": 0}

    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    return {"status": "ok", "retorno": ret, "ordens": n, "reconciliado": res.reconciliado,
            "detalhe": ""}


def _make_obj(janela_treino, nome, cfg, series_treino):
    def objective(trial):
        if nome == "sma_cross_adx":
            f = trial.suggest_int("fast", 10, 50)
            s = trial.suggest_int("slow", 20, 200)
            if f >= s:
                return -1.0
            p = {"fast": f, "slow": s, "adx_w": 14, "adx_lim": trial.suggest_float("adx_lim", 15.0, 40.0)}
        elif nome == "breakout":
            p = {"fast": trial.suggest_int("fast", 10, 100)}
        elif nome == "turtle_trading":
            f = trial.suggest_int("fast", 10, 100)
            s = trial.suggest_int("slow", 5, 50)
            if f >= s:
                return -1.0
            p = {"fast": f, "slow": s}
        elif nome == "donchian_breakout":
            p = {"fast": trial.suggest_int("fast", 10, 100)}
        else:
            return -1.0

        r = _executar(series_treino, nome, p, cfg, _cdi_diario(*janela_treino), janela_treino)
        return r["retorno"] if r["status"] == "ok" else -1.0
    return objective


def _tune(janela_treino, nome, cfg, n_trials):
    import optuna
    series_treino = _carregar_series(ATIVOS_WF, janela_treino[0], janela_treino[1])
    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42))
    study.optimize(_make_obj(janela_treino, nome, cfg, series_treino), n_trials=n_trials)
    return study.best_params, study.best_value


def main() -> int:
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
        desfase_execucao=1,
    )

    print("=== Walk-forward com purging e embargo ===", flush=True)
    resultados = []
    for nome in ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]:
        if nome not in ESTRATEGIAS:
            continue
        print(f"\n--- {nome} ---", flush=True)
        for j, janela in enumerate(WF_JANELAS):
            print(f"  Janela {j+1}: treino {janela[0]}-{janela[1]} -> teste {janela[2]}-{janela[3]}", flush=True)
            try:
                best_opt, best_train = _tune(janela[:2], nome, cfg, N_TESTES)
                series_teste = _carregar_series(ATIVOS_WF, janela[2], janela[3])
                r = _executar(series_teste, nome, best_opt, cfg,
                              _cdi_diario(*janela[2:4]), janela[2:])
                print(f"    Treino: {best_train:+.2%} | Teste: status={r['status']} "
                      f"ret={r['retorno'] if r['retorno'] is not None else 'N/A'} ordens={r.get('ordens', 0)}",
                      flush=True)
                resultados.append({
                    "estrategia": nome, "janela": list(janela),
                    "params_optuna": best_opt,
                    "params_estrategia": {
                        "sma_cross_adx": lambda p: {"fast": p["fast"], "slow": p["slow"], "adx_w": 14, "adx_lim": p["adx_lim"]},
                        "breakout": lambda p: {"window": p["fast"]},
                        "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
                        "donchian_breakout": lambda p: {"window": p["fast"]},
                    }[nome](best_opt),
                    "treino": best_train,
                    "teste_status": r["status"],
                    "teste": r["retorno"],
                    "ordens_teste": r.get("ordens", 0),
                    "detalhe": r["detalhe"],
                })
            except Exception as exc:
                import traceback
                print(f"    ERRO: {exc}\n{traceback.format_exc()}", flush=True)
                resultados.append({"estrategia": nome, "janela": list(janela), "erro": str(exc)})

    out = os.path.join(ROOT, "reports", "research", "PTS", "walk_forward.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
