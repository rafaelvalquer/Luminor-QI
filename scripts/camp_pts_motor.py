"""CAMP-PTS-MotorExecucao: triagem de estrategias usando o MotorExecucao oficial.

Utiliza OHLC real, MotorExecucao (nao backtest_causal), custos reais,
CDI centralizado. Resultado por estrategia.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles, serie_ohlc, _construir_sinal
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.strategies.strategies import ESTRATEGIAS
from core.macro.cdi import cdi_diario_decimal


ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
ATIVOS_20 = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]


def _carregar_series(ativos, ini, fim):
    """Carrega candles e retorna dict ticker -> (candles, ohlc)."""
    out = {}
    for a in ativos:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        ohlc = serie_ohlc(cs)
        if len(ohlc) >= 150:
            out[a] = (cs, ohlc)
    return out


def carregar_series_warmup(ativos, ini, fim, warmup_dias=250):
    """Carrega com warmup antes de `ini` e devolve (series, data_inicio).

    O motor recebe a serie completa (com warmup) e `data_inicio=ini`; assim os
    indicadores veem historia passada, mas nenhuma ordem ocorre antes de ini
    (purging do warmup). O retorno e medido a partir de ini.
    """
    from datetime import date, timedelta
    ini_d = date(ini, 1, 1) if isinstance(ini, int) else pd.Timestamp(ini).date()
    fim_d = date(fim, 12, 31) if isinstance(fim, int) else pd.Timestamp(fim).date()
    ini_w = ini_d - timedelta(days=warmup_dias)
    return _carregar_series(ativos, ini_w.year, fim_d.year), ini_d


def _default_params(nome: str) -> dict:
    if nome == "sma_cross":
        return {"fast": 20, "slow": 60}
    if nome == "ema_cross":
        return {"fast": 12, "slow": 26}
    if nome == "rsi":
        return {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0}
    if nome == "momentum":
        return {"window": 20}
    if nome == "reversao_media":
        return {"window": 20}
    if nome == "breakout":
        return {"window": 20}
    if nome == "bollinger":
        return {"window": 20}
    if nome == "adx":
        return {"window": 14}
    if nome == "macd":
        return {}
    if nome == "combinada":
        return {"modo": "sma+rsi"}
    if nome == "donchian_breakout":
        return {"window": 20}
    if nome == "supertrend":
        return {"window": 10, "mult": 3.0}
    if nome == "turtle_trading":
        return {"entry_w": 20, "exit_w": 10}
    if nome == "median_cross":
        return {"fast": 9, "slow": 21}
    if nome == "pullback_ema21":
        return {}
    if nome == "sma_cross_ema200":
        return {"fast": 20, "slow": 60, "ema_w": 200}
    if nome == "sma_cross_adx":
        return {"fast": 20, "slow": 60, "adx_w": 14, "adx_lim": 25.0}
    if nome == "hybrid_a":
        return {"fast": 9, "slow": 21, "ema200_w": 200, "adx_w": 14, "adx_lim": 25.0}
    if nome == "hybrid_b":
        return {"st_w": 10, "st_mult": 3.0, "vol_window": 20, "vol_limiar": 1.0}
    if nome == "hybrid_c":
        return {"fast": 9, "slow": 21, "trend_w": 50}
    return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ativos", default="5", choices=["5", "20"])
    ap.add_argument("--ini", type=int, default=2021)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--custo", type=float, default=0.006)
    ap.add_argument("--stop", type=float, default=0.05)
    ap.add_argument("--alvo", type=float, default=0.10)
    ap.add_argument("--trailing", type=float, default=0.0)
    args = ap.parse_args()

    ativos = ATIVOS_5 if args.ativos == "5" else ATIVOS_20
    series = _carregar_series(ativos, args.ini, args.fim)
    print(f"Series OHLC: {len(series)} ativos")

    cdi_series = cdi_diario_decimal(args.ini, args.fim)
    cdi_mean = float(cdi_series.mean()) if len(cdi_series) > 0 else 0.0
    print(f"CDI medio diario: {cdi_mean:.4%}")

    resultados = []
    for nome in ESTRATEGIAS:
        params = _default_params(nome)

        cfg = ExecucaoConfig(
            capital_inicial=1_000_000.0,
            taxa_corretagem=args.custo / 2,
            taxa_emolumentos=args.custo / 2,
            slippage=0.001,
            fator_alocacao=0.20,
            stop_pct=args.stop,
            alvo_pct=args.alvo,
            desfase_execucao=1,
        )

        # sinais por ativo (adaptado ao MotorExecucao)
        sinais = {}
        series_motor = {}
        for ticker, (candles, ohlc) in series.items():
            sinais[ticker] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
            series_motor[ticker] = ohlc

        def sinal(ticker, ts, preco):
            return sinais[ticker](ticker, ts, preco)

        motor = MotorExecucao(cfg)

        def gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                   stop=args.stop, alvo=args.alvo, trailing=args.trailing):
            gestor_stop_alvo(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts,
                             stop_pct=stop, alvo_pct=alvo, trailing_pct=trailing)

        res = motor.executar(series_motor, sinal, strategy_id=nome, gestor=gestor)
        ret = (res.patrimonio_final / cfg.capital_inicial - 1.0) if cfg.capital_inicial > 0 else 0.0
        print(f"{nome:25s} ret={ret:.2%} ordens={len(res.ordens)} custos={res.custos_total:,.0f} "
              f"maxdd={res.max_drawdown:.2f}% recon={res.reconciliado}")
        resultados.append({
            "estrategia": nome,
            "retorno": ret,
            "patrimonio_final": res.patrimonio_final,
            "ordens": len(res.ordens),
            "custos": res.custos_total,
            "maxdd": res.max_drawdown,
            "reconciliado": res.reconciliado,
        })

    out = os.path.join(ROOT, "reports", "research", "PTS", f"pts_motor_{args.ativos}ativos_{args.ini}_{args.fim}.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}")


if __name__ == "__main__":
    main()
