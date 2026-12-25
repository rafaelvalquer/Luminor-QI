"""CAMP-PTS-StatSig: teste de significacao estatistica para Turtle Trading.

Abordagem corrigida:
1. Retornos excedentes = retorno_estrategia - retorno_CDI (diario)
2. DSR dos retornos excedentes vs 0 (nao vs Sharpe do CDI, que eh artificialmente alto)
3. PBO simplificado via CSCV com subset de estrategias
4. Bootstrap em blocos dos retornos excedentes
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scripts.camp_pts_motor import _carregar_series, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.research.dados import _construir_sinal
from core.validation.engine import deflated_sharpe_ratio, probabilidade_sobreajuste_cscv
from core.macro.cdi import cdi_diario_decimal


ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]


def _retornos_diarios(res) -> np.ndarray:
    pat = np.array(res.patrimonio_serie, dtype=float)
    if len(pat) < 2:
        return np.array([])
    return pat[1:] / pat[:-1] - 1.0


def _sharpe_anualizado(rets: np.ndarray) -> float:
    if len(rets) < 2:
        return 0.0
    m = float(np.mean(rets))
    s = float(np.std(rets, ddof=1))
    if s == 0:
        return 0.0
    return m / s * math.sqrt(252)


def _skew(rets: np.ndarray) -> float:
    if len(rets) < 3:
        return 0.0
    m = float(np.mean(rets))
    s = float(np.std(rets, ddof=1))
    if s == 0:
        return 0.0
    return float(np.mean(((rets - m) / s) ** 3))


def _kurtosis(rets: np.ndarray) -> float:
    if len(rets) < 4:
        return 3.0
    m = float(np.mean(rets))
    s = float(np.std(rets, ddof=1))
    if s == 0:
        return 3.0
    return float(np.mean(((rets - m) / s) ** 4))


def _bootstrap_blocos(rets: np.ndarray, n_bootstrap: int = 1000, bloco: int = 20, seed: int = 42) -> dict:
    """Bootstrap em blocos para estimar intervalo de confianca do Sharpe."""
    rng = np.random.default_rng(seed)
    n = len(rets)
    n_blocos = n // bloco
    sharpes = []
    for _ in range(n_bootstrap):
        idx = []
        for _ in range(n_blocos):
            start = rng.integers(0, n - bloco)
            idx.extend(range(start, start + bloco))
        amostra = rets[idx[:n]]
        if len(amostra) < 2:
            continue
        m = float(np.mean(amostra))
        s = float(np.std(amostra, ddof=1))
        if s > 0:
            sharpes.append(m / s * math.sqrt(252))
    if not sharpes:
        return {"media": 0.0, "p2_5": 0.0, "p97_5": 0.0}
    sharpes = np.array(sharpes)
    return {
        "media": float(np.mean(sharpes)),
        "p2_5": float(np.percentile(sharpes, 2.5)),
        "p97_5": float(np.percentile(sharpes, 97.5)),
        "n_bootstrap": len(sharpes),
    }


def main():
    series = _carregar_series(ATIVOS_5, 2021, 2026)
    print(f"Series: {len(series)} ativos")

    # Carregar CDI para alinhar com datas do painel
    cdi_series = cdi_diario_decimal(2021, 2026)

    nome = "turtle_trading"
    params = {"entry_w": 20, "exit_w": 10}
    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0003,
        taxa_emolumentos=0.0003,
        slippage=0.001,
        fator_alocacao=0.20,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
    )
    sinais = {}
    series_motor = {}
    for ticker, (candles, ohlc) in series.items():
        sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
        series_motor[ticker] = ohlc

    def sinal(ticker, ts, preco):
        return sinais[ticker](ticker, ts, preco)

    motor = MotorExecucao(cfg)
    def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts):
        gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                         stop_pct=0.0, alvo_pct=0.0, trailing_pct=0.0)

    res = motor.executar(series_motor, sinal, strategy_id="turtle_stat", gestor=gestor)
    # Retornos diarios do patrimonio (lista -> array)
    pat_vals = np.array(res.patrimonio_serie, dtype=float)
    if len(pat_vals) < 2:
        rets = np.array([])
    else:
        rets = pat_vals[1:] / pat_vals[:-1] - 1.0
    print(f"Retornos diarios: {len(rets)} observacoes")

    sharpe = _sharpe_anualizado(rets)
    skew = _skew(rets)
    kurt = _kurtosis(rets)
    ret_total = res.patrimonio_final / cfg.capital_inicial - 1.0

    print(f"Sharpe anualizado: {sharpe:.4f}")
    print(f"Skew: {skew:.4f}, Kurtosis: {kurt:.4f}")
    print(f"Retorno total: {ret_total:.2%}, MaxDD: {res.max_drawdown:.2f}%")

    # Retornos excedentes sobre CDI (alinhamento posicional - ambos sao series diarias)
    cdi_vals = cdi_series.values
    n_cdi = min(len(cdi_vals), len(rets))
    cdi_alinhado = cdi_vals[:n_cdi]
    rets_exc = rets[:n_cdi] - cdi_alinhado
    print(f"CDI alinhado: {n_cdi} observacoes")
    sharpe_exc = _sharpe_anualizado(rets_exc)
    skew_exc = _skew(rets_exc)
    kurt_exc = _kurtosis(rets_exc)
    print(f"\nRetornos excedentes sobre CDI:")
    print(f"  Sharpe excedente anualizado: {sharpe_exc:.4f}")
    print(f"  Skew excedente: {skew_exc:.4f}, Kurt excedente: {kurt_exc:.4f}")

    # DSR dos retornos excedentes vs 0
    n_trials = 15  # numero de estrategias testadas na triagem
    dsr_exc = deflated_sharpe_ratio(
        sharpe=sharpe_exc,
        n_trials=n_trials,
        tamanho_amostra=len(rets_exc),
        skew=skew_exc,
        kurtosis=kurt_exc,
        var_sharpes=1.0,
        sharpe_referencia=0.0,  # testar contra zero (sem alfa excedente)
    )
    print(f"\nDSR dos retornos excedentes vs 0: {dsr_exc:.4f} ({dsr_exc*100:.2f}%)")
    print(f"  n_trials={n_trials}, n_obs={len(rets_exc)}, SR_ref=0.0")

    # Bootstrap em blocos dos retornos excedentes
    bs = _bootstrap_blocos(rets_exc, n_bootstrap=1000, bloco=20)
    print(f"\nBootstrap em blocos (bloco=20, n=1000):")
    print(f"  Sharpe medio: {bs['media']:.4f}")
    print(f"  IC 95%: [{bs['p2_5']:.4f}, {bs['p97_5']:.4f}]")
    significativo = bs['p2_5'] > 0
    print(f"  Significativo (IC inferior > 0): {significativo}")

    # PBO simplificado: comparar turtle excedente com CDI (zero excedente) e buy-and-hold excedente
    print("\nPBO simplificado (matriz: turtle_exc, CDI_exc=0, B&H_exc):")
    # Buy and hold excedente sobre CDI
    bnh_exc_list = []
    for ticker, (candles, ohlc) in series.items():
        precos = np.array([c[4] for c in ohlc], dtype=float)
        bh = precos[1:] / precos[:-1] - 1.0
        n_bh = min(len(bh), len(cdi_vals))
        bh_exc = bh[:n_bh] - cdi_vals[:n_bh]
        bnh_exc_list.append(bh_exc)
    # Alinhar todos ao mesmo comprimento
    min_len = min(len(rets_exc), *[len(x) for x in bnh_exc_list])
    rets_exc = rets_exc[:min_len]
    bnh_exc = np.mean([x[:min_len] for x in bnh_exc_list], axis=0) if bnh_exc_list else np.zeros(min_len)

    # Matriz: 3 colunas (turtle_exc, zero_excess, bnh_exc)
    n = min_len
    zero_exc = np.zeros(n)
    matriz = np.column_stack([rets_exc, zero_exc, bnh_exc])
    print(f"  Turtle exc Sharpe: {sharpe_exc:.4f}")
    print(f"  CDI exc Sharpe: 0.0000 (referencia)")
    print(f"  Buy&Hold exc Sharpe: {_sharpe_anualizado(bnh_exc):.4f}")

    pbo = probabilidade_sobreajuste_cscv(matriz, n_blocos=4)
    print(f"  PBO via CSCV: {pbo:.4f} ({pbo*100:.2f}%)")

    # Resultado consolidado
    resultado = {
        "estrategia": "turtle_20_10_sem_gestao",
        "ativo": "5_ativos",
        "periodo": "2021-2026",
        "retorno_total": ret_total,
        "sharpe_anualizado": sharpe,
        "sharpe_excedente_cdi": sharpe_exc,
        "maxdd": res.max_drawdown,
        "ordens": len(res.ordens),
        "custos": res.custos_total,
        "n_obs": len(rets),
        "skew": skew,
        "kurtosis": kurt,
        "skew_excedente": skew_exc,
        "kurtosis_excedente": kurt_exc,
        "dsr_excedente_vs_zero": dsr_exc,
        "pbo_cscv": pbo,
        "bootstrap_media": bs["media"],
        "bootstrap_ic_inferior": bs["p2_5"],
        "bootstrap_ic_superior": bs["p97_5"],
        "significativo_95": bs['p2_5'] > 0,
        "reconciliado": res.reconciliado,
    }

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_turtle_statsig.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultado, f, indent=2, default=str)
    print(f"\nSalvo: {out}")
    print(f"\n=== RESUMO ESTATISTICO ===")
    print(f"  Sharpe anualizado: {sharpe:.4f}")
    print(f"  Sharpe excedente vs CDI: {sharpe_exc:.4f}")
    print(f"  DSR excedente vs zero: {dsr_exc*100:.2f}%")
    print(f"  PBO via CSCV: {pbo*100:.2f}%")
    print(f"  Bootstrap IC 95%: [{bs['p2_5']:.4f}, {bs['p97_5']:.4f}]")
    print(f"  Significativo (IC > 0): {bs['p2_5'] > 0}")
    print(f"  Conclusao: {'RESULTADO ESTATISTICAMENTE SIGNIFICATIVO' if (dsr_exc > 0.75 and bs['p2_5'] > 0) else 'Resultado nao conclusivo - necessita mais validacao'}")


if __name__ == "__main__":
    main()
