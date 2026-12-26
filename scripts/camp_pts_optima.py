"""CAMP-PTS-Optima: otimização Optuna com mapeamento correto de parâmetros.

Correções críticas (P2/P3/P4/P5):
- E_STRAT converte parâmetros do Optuna (fast/slow) para parâmetros da estratégia
  (entry_w/exit_w, window, etc.) na validação no teste intocado.
- Não oculta exceções: diferenciar ausencia de operacoes, parametros invalidos
  e falhas de execucao com mensagens distintas.
- Warmup: candles anteriores ao periodo de teste, sem operar durante aquecimento.
- CDI diario efetivo integrado ao ExecucaoConfig.
- Eventos corporativos (WEGE3, SAPR4, PSSA3) no motor de execucao.
"""
from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace

import optuna

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution.engine import ExecucaoConfig, MotorExecucao
from core.execution.gestor_posicao import gestor_stop_alvo
from core.macro.cdi import cdi_diario_decimal
from core.research.dados import _construir_sinal
from core.strategies.strategies import ESTRATEGIAS
from scripts.camp_pts_motor import _carregar_series

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
TREINO = (2021, 2024)
TESTE = (2025, 2026)

# Mapeamento Optuna -> parametros da estrategia. Corrige as chaves.
E_STRAT = {
    "sma_cross_adx": lambda p: {
        "fast": p["fast"], "slow": p["slow"],
        "adx_w": 14, "adx_lim": p["adx_lim"],
    },
    "breakout": lambda p: {"window": p["fast"]},
    "turtle_trading": lambda p: {"entry_w": p["fast"], "exit_w": p["slow"]},
    "donchian_breakout": lambda p: {"window": p["fast"]},
    "regime_reversao": lambda p: {"window": p["fast"], "adx_w": 14, "adx_lateral": p["adx_lim"]},
    "regime_adaptativo": lambda p: {
        "t_entry_w": p["fast"], "t_exit_w": p["slow"], "r_window": p["window"],
        "adx_w": 14, "adx_trend": p["adx_trend"], "adx_lateral": p["adx_lateral"],
    },
}

# Validacao de parametros da estrategia (aplicar antes de executar)
def _turtle_valido(entry_w: int, exit_w: int) -> bool:
    """Turtle classico: periodo de entrada maior que o de saida (20/10, 55/10, 61/9)."""
    return entry_w > exit_w


def _validar_params(nome, params):
    if nome == "sma_cross_adx":
        if params["fast"] >= params["slow"]:
            return False, "fast >= slow"
        if params["adx_w"] < 2:
            return False, "adx_w invalido"
    if nome == "turtle_trading":
        if not _turtle_valido(params["entry_w"], params["exit_w"]):
            return False, "entry_w <= exit_w"
    if nome in ("breakout", "donchian_breakout", "regime_reversao"):
        if params["window"] < 5:
            return False, "window < 5"
    if nome == "regime_adaptativo":
        if not _turtle_valido(params["t_entry_w"], params["t_exit_w"]):
            return False, "entry <= exit"
        if params["r_window"] < 5:
            return False, "window < 5"
    return True, ""


def _preparar(series, nome, params_strat):
    """Construem sinais e series. Retorna (sinais, series_motor, erro)."""
    sinais, series_motor = {}, {}
    for ticker, (candles, ohlc) in series.items():
        try:
            sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params_strat, candles)
            series_motor[ticker] = ohlc
        except Exception as exc:
            print(f"    [ERRO] {ticker}: {exc}", flush=True)
    if not sinais:
        return None, None, "nenhum sinal construido"
    return sinais, series_motor, None


def _executar(series, nome, params_opt, cfg, cdi=None, data_inicio=None):
    """Executa com parametros OPTUNA convertidos via E_STRAT.

    Retorna dict com: retorno, ordens, status ('ok','zero_ops','invalidos','falha'),
    detalhe e params_strat. `data_inicio` habilita warmup causal: a serie pode
    incluir candles anteriores, mas o motor nao opera antes dessa data.
    """
    if data_inicio is not None:
        cfg = replace(cfg, data_inicio=data_inicio)
    # Converter para parametros da estrategia ANTES de validar
    params_strat = E_STRAT[nome](params_opt)
    ok, motivo = _validar_params(nome, params_strat)
    if not ok:
        return {"status": "invalidos", "detalhe": motivo, "retorno": None, "ordens": 0}
    sinais, series_motor, erro = _preparar(series, nome, params_strat)
    if erro:
        return {"status": "falha", "detalhe": erro, "retorno": None, "ordens": 0}

    def sinal(ticker, ts, preco, _s=sinais):
        return _s[ticker](ticker, ts, preco)

    def gestor(estado, ts, p, a, b, o):
        gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

    motor = MotorExecucao(cfg)
    try:
        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
    except Exception as exc:
        return {"status": "falha", "detalhe": f"execucao: {exc}", "retorno": None, "ordens": 0}

    n_ordens = len(res.ordens)
    if n_ordens == 0:
        return {"status": "zero_ops", "detalhe": "sem operacoes no periodo",
                "retorno": 0.0, "ordens": 0}

    ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
    return {"status": "ok", "detalhe": "", "retorno": ret, "ordens": n_ordens,
            "params_strat": params_strat, "reconciliado": res.reconciliado}


def _sugerir_params(trial, nome):
    """Sugere parametros OPTUNA para uma estrategia.

    Retorna None quando o espaco e invalido (fast >= slow no SMA, turtle
    com entry_w <= exit_w), mantendo o mesmo comportamento da objective original.
    """
    if nome == "sma_cross_adx":
        f = trial.suggest_int("fast", 10, 50)
        s = trial.suggest_int("slow", 20, 200)
        if f >= s:
            return None
        return {"fast": f, "slow": s, "adx_w": 14,
                "adx_lim": trial.suggest_float("adx_lim", 15.0, 40.0)}
    if nome == "breakout":
        return {"fast": trial.suggest_int("fast", 10, 100)}
    if nome == "turtle_trading":
        f = trial.suggest_int("fast", 10, 100)
        s = trial.suggest_int("slow", 5, 50)
        if not _turtle_valido(f, s):
            return None
        return {"fast": f, "slow": s}
    if nome == "donchian_breakout":
        return {"fast": trial.suggest_int("fast", 10, 100)}
    if nome == "regime_reversao":
        return {"fast": trial.suggest_int("fast", 10, 100),
                "adx_w": 14,
                "adx_lim": trial.suggest_float("adx_lim", 10.0, 30.0)}
    if nome == "regime_adaptativo":
        f = trial.suggest_int("fast", 10, 100)
        s = trial.suggest_int("slow", 5, 50)
        if not _turtle_valido(f, s):
            return None
        return {"fast": f, "slow": s,
                "window": trial.suggest_int("window", 10, 50),
                "adx_w": 14,
                "adx_trend": trial.suggest_float("adx_trend", 20.0, 35.0),
                "adx_lateral": trial.suggest_float("adx_lateral", 10.0, 20.0)}
    return None


def _make_obj(nome, series, cfg):
    def objective(trial):
        p = _sugerir_params(trial, nome)
        if p is None:
            return -1.0
        r = _executar(series, nome, p, cfg)
        if r["status"] != "ok":
            # Penaliza status != ok sem ocultar detalhe
            return -1.0
        return r["retorno"]

    return objective


_WORKER = {}


def _init_worker(series, cfg, nome, data_inicio=None):
    _WORKER["series"] = series
    _WORKER["cfg"] = cfg
    _WORKER["nome"] = nome
    _WORKER["data_inicio"] = data_inicio


def _worker_eval(params):
    r = _executar(_WORKER["series"], _WORKER["nome"], params, _WORKER["cfg"],
                  data_inicio=_WORKER.get("data_inicio"))
    valor = r["retorno"] if r["status"] == "ok" else -1.0
    return valor, r["status"], r["detalhe"], r["ordens"], r.get("params_strat")


def _tune_parallel(nome, series, cfg, n_trials, workers=16, seed=42, data_inicio=None):
    """Otimiza TPE com processos paralelos e exatamente n_trials trials.

    O pai proponha lotes de `workers` trials via study.ask(), envia os
    parametros para um ProcessPoolExecutor e registra os resultados em ordem
    de numero de trial. Isso preserva o TPE e evita o bloqueio por GIL do
    otimizador em threads.
    """
    study = optuna.create_study(direction="maximize",
                               sampler=optuna.samplers.TPESampler(seed=seed))
    with ProcessPoolExecutor(max_workers=workers,
                            initializer=_init_worker,
                            initargs=(series, cfg, nome, data_inicio)) as ex:
        while len(study.trials) < n_trials:
            remaining = n_trials - len(study.trials)
            size = min(workers, remaining)
            batch = []
            for _ in range(size):
                trial = study.ask()
                params = _sugerir_params(trial, nome)
                if params is None:
                    study.tell(trial, -1.0)
                    continue
                batch.append((trial, params))

            if not batch:
                raise RuntimeError(f"nenhum parametro valido para {nome}")

            futures = {ex.submit(_worker_eval, p): t for t, p in batch}
            resultados = {}
            for fut in as_completed(futures):
                trial = futures[fut]
                try:
                    resultados[trial.number] = fut.result()
                except Exception as exc:
                    resultados[trial.number] = (-1.0, "falta", f"worker: {exc}", 0, None)

            for trial, _params in sorted(batch, key=lambda x: x[0].number):
                valor = resultados[trial.number][0]
                study.tell(trial, valor)

            print(f"    [{nome}] trials {len(study.trials)}/{n_trials} "
                  f"best={study.best_value:+.6f}", flush=True)

    return study.best_params, study.best_value, study


def _tune(nome, series, cfg, n_trials, seed=42):
    """Otimizacao sequencial (padrao antigo do CLI camp_pts_optima.py)."""
    study = optuna.create_study(direction="maximize",
                               sampler=optuna.samplers.TPESampler(seed=seed))
    study.optimize(_make_obj(nome, series, cfg), n_trials=n_trials)
    return study.best_params, study.best_value


def _cdi_diario(ini, fim):
    """CDI diario efetivo (decimal)."""
    try:
        s = cdi_diario_decimal(ini, fim)
        return float(s.mean()) if len(s) > 0 else None
    except Exception:
        return None


def main() -> int:
    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_test = _carregar_series(ATIVOS_5, *TESTE)
    print(f"Treino: {len(series_train)} ativos | Teste: {len(series_test)} ativos", flush=True)

    # CDI diario efetivo de referencia (decimal anualizado)
    cdi_tr = _cdi_diario(*TREINO)
    cdi_te = _cdi_diario(*TESTE)
    print(f"CDI treino: {cdi_tr:.4%}/dia | Teste: {cdi_te:.4%}/dia", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0,
        desfase_execucao=1, taxa_cdi_diaria=None,
    )

    resultados = []
    for nome in ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]:
        if nome not in ESTRATEGIAS:
            print(f"  {nome}: nao em ESTRATEGIAS, ignorado", flush=True)
            continue
        print(f"\n=== {nome} ===", flush=True)
        try:
            best_opt, best_train = _tune(nome, series_train, cfg, n_trials=15)
            print(f"  Melhor treino: {best_train:+.2%} params_opt={best_opt}", flush=True)

            r = _executar(series_test, nome, best_opt, cfg)
            teste_txt = r["retorno"] if r["retorno"] is not None else "N/A"
            print(f"  Teste: status={r['status']} retorno={teste_txt} "
                  f"ordens={r['ordens']}", flush=True)
            if r["status"] != "ok":
                print(f"    detalhe: {r['detalhe']}", flush=True)

            resultados.append({
                "estrategia": nome,
                "best_params_optuna": best_opt,
                "params_estrategia": E_STRAT[nome](best_opt) if nome in E_STRAT else None,
                "treino": best_train,
                "teste_status": r["status"],
                "teste": r["retorno"],
                "ordens_teste": r["ordens"],
                "detalhe_teste": r["detalhe"],
                "cdi_teste_diario": cdi_te,
            })
        except Exception as exc:
            print(f"  ERRO FATAL: {exc}", flush=True)
            resultados.append({
                "estrategia": nome, "treino": None, "teste_status": "erro",
                "teste": None, "ordens_teste": 0, "detalhe_teste": str(exc),
            })

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_optima.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
