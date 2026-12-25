"""Ciclo 4 - Experimento quantitativo REAL com base 2000-2026.

Executa estrategias com MotorExecucao sobre dados reais do Parquet
(COTAHIST 2000-2026) para os 20 ativos do universo Luminor.

Compara retorno absoluto vs CDI (SGS 12) e reporta por ativo e agregado.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import duckdb
import pandas as pd

from scripts.camp_pts_motor import ATIVOS_20, ESTRATEGIAS
from core.execution.engine import MotorExecucao, ExecucaoConfig
from core.execution.gestor_posicao import gestor_stop_alvo
from core.macro.cdi import cdi_diario_decimal
from core.research.dados import _construir_sinal

ATIVOS_UNIVERSO = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3", "SAPR4",
    "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3", "KLBN4", "MDIA3",
    "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

PARQUET_GLOB = "data/curated/b3/cotahist/ano=*/*.parquet"


def _carregar_parquet_ativo(ativo: str, ini: int, fim: int) -> pd.DataFrame | None:
    """Carrega candles de um ativo do Parquet para um período."""
    con = duckdb.connect()
    try:
        df = con.execute(
            f"""
            SELECT data_pregao, preabe, premax, premim, preult, quatot, voltot
            FROM read_parquet('{PARQUET_GLOB}', hive_partitioning=true)
            WHERE codneg = '{ativo}'
              AND CAST(data_pregao AS DATE) >= DATE '{ini}-01-01'
              AND CAST(data_pregao AS DATE) <= DATE '{fim}-12-31'
            ORDER BY data_pregao
            """
        ).fetchdf()
    except Exception as exc:
        print(f"  {ativo}: ERRO ao carregar parquet: {exc}")
        con.close()
        return None
    con.close()
    if df.empty:
        return None
    df["data_pregao"] = pd.to_datetime(df["data_pregao"])
    # COTAHIST preços têm 2 casas implícitas -> /100
    for col in ["preabe", "premax", "premim", "preult"]:
        df[col] = pd.to_numeric(df[col], errors="coerce") / 100.0
    df["quatot"] = pd.to_numeric(df["quatot"], errors="coerce")
    df = df.rename(columns={"preabe": "abertura", "premax": "maxima", "premim": "minima",
                            "preult": "fechamento", "quatot": "volume"})
    return df


def _df_para_ohlc(df: pd.DataFrame) -> list:
    """Converte DataFrame para lista de tuples OHLC para o MotorExecucao."""
    return [
        (row["data_pregao"].date(), float(row["abertura"]), float(row["maxima"]),
         float(row["minima"]), float(row["fechamento"]))
        for _, row in df.iterrows()
    ]


def _periodos() -> list[tuple[int, int, str]]:
    """Define períodos de teste: crises e períodos distintos."""
    return [
        (2000, 2002, "bolha_pontocom"),
        (2008, 2009, "crise_2008"),
        (2020, 2020, "pandemia_2020"),
        (2021, 2026, "pos_pandemia"),
        (2000, 2026, "periodo_completo"),
    ]


STRATEGIES = [
    ("turtle_trading", {"entry_w": 20, "exit_w": 10}),
    ("regime_turtle", {"entry_w": 20, "exit_w": 10, "adx_w": 14, "adx_trend": 25.0}),
    ("regime_reversao", {"window": 20, "adx_w": 14, "adx_lateral": 15.0}),
    ("regime_adaptativo", {"t_entry_w": 20, "t_exit_w": 10, "r_window": 20,
                           "adx_w": 14, "adx_trend": 25.0, "adx_lateral": 15.0}),
    ("reversao_media", {"window": 20}),
]


def main() -> int:
    resultados = []

    # CDI de referência para todo o período
    print("Carregando CDI (SGS 12) 2000-2026...", flush=True)
    try:
        cdi_series = cdi_diario_decimal(2000, 2026)
        cdi_mean_diario = float(cdi_series.mean()) if len(cdi_series) > 0 else 0.0
        cdi_aa = (1.0 + cdi_mean_diario) ** 252 - 1.0
        print(f"  CDI medio diario: {cdi_mean_diario:.4%} | anualizado: {cdi_aa:.2%}", flush=True)
    except Exception as exc:
        print(f"  CDI: ERRO - {exc}", flush=True)
        cdi_aa = 0.0
        cdi_series = pd.Series(dtype=float)

    for ini, fim, label in _periodos():
        print(f"\n=== Periodo {label} ({ini}-{fim}) ===", flush=True)

        series_motor = {}
        series_info = {}
        for ativo in ATIVOS_UNIVERSO:
            df = _carregar_parquet_ativo(ativo, ini, fim)
            if df is None or df.empty:
                continue
            ohlc = _df_para_ohlc(df)
            if len(ohlc) < 150:
                continue
            series_motor[ativo] = ohlc
            series_info[ativo] = {"n_candles": len(ohlc), "primeiro": str(df["data_pregao"].iloc[0].date()),
                                  "ultimo": str(df["data_pregao"].iloc[-1].date())}

        print(f"  Ativos carregados: {len(series_motor)}/{len(ATIVOS_UNIVERSO)}", flush=True)

        for nome, params in STRATEGIES:
            if nome not in ESTRATEGIAS:
                continue

            sinais = {}
            for ativo, ohlc in series_motor.items():
                # Reconstruir candles simples para _construir_sinal
                # _construir_sinal espera objetos com .data, .fechamento, .maxima, .minima
                class Candle:
                    def __init__(self, d, fe, ma, mi):
                        self.data = d
                        self.fechamento = fe
                        self.maxima = ma
                        self.minima = mi

                from datetime import date as _date
                candles = [
                    Candle(ts[0] if isinstance(ts[0], _date) else _date.fromisoformat(ts[0]), ts[4], ts[2], ts[3])
                    for ts in ohlc
                ]
                try:
                    sinais[ativo] = _construir_sinal(ESTRATEGIAS[nome], params, candles)
                except Exception as exc:
                    print(f"    {ativo} {nome}: ERRO sinal: {exc}", flush=True)
                    continue

            if not sinais:
                continue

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

            def sinal(tkr, ts, preco, _s=sinais):
                return _s[tkr](tkr, ts, preco)

            def gestor(estado, ts, p, a, b, o):
                gestor_stop_alvo(estado, ts, p, a, b, o, stop_pct=0.0, alvo_pct=0.0,
                                 trailing_pct=0.0)

            motor = MotorExecucao(cfg)
            try:
                res = motor.executar(series_motor, sinal,
                                     strategy_id=f"{nome}@{label}", gestor=gestor)
                ret = (res.patrimonio_final / cfg.capital_inicial - 1.0)
                print(f"  {nome:22s} ret={ret:+7.2%} ordens={len(res.ordens):4d} "
                      f"custos={res.custos_total:>8,.0f} maxdd={res.max_drawdown:6.2f}% "
                      f"recon={res.reconciliado}", flush=True)
                resultados.append({
                    "periodo": label, "ini": ini, "fim": fim,
                    "estrategia": nome, "retorno": ret,
                    "ordens": len(res.ordens), "custos": res.custos_total,
                    "maxdd": res.max_drawdown, "reconciliado": res.reconciliado,
                    "ativos": len(series_motor),
                    "cdi_aa_referencia": cdi_aa,
                })
            except Exception as exc:
                print(f"  {nome:22s} ERRO: {exc}", flush=True)

    # Resumo por estrategia (agregado por período)
    print("\n\n=== RESUMO POR ESTRATEGIA ===", flush=True)
    for nome, _ in STRATEGIES:
        if nome not in ESTRATEGIAS:
            continue
        sub = [r for r in resultados if r["estrategia"] == nome]
        if not sub:
            continue
        rets = [r["retorno"] for r in sub]
        print(f"  {nome:22s} ret_medio={sum(rets)/len(rets):+7.2%} "
              f"ret_melhor={max(rets):+7.2%} ret_pior={min(rets):+7.2%} "
              f"n_periodos={len(sub)}", flush=True)

    out = os.path.join(ROOT, "reports", "research", "PTS", "pts_experimento_real_2000_2026.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    print(f"\nSalvo: {out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
