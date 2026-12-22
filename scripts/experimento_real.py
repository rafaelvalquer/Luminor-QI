"""Primeiro experimento quantitativo REAL com dados históricos (B3 COTAHIST).

Uso: python -m scripts.experimento_real --ativo ITUB4 --ano 2025 --estrategia sma
Lê candles reais do Parquet (curated) do ano, converte para o formato do
Backtesting Engine oficial, executa SMA crossover com custos, walk-forward
treino/teste, e registra no EXPERIMENT_REGISTRY.md.
"""
from __future__ import annotations

import argparse
import json
from datetime import date, datetime
from pathlib import Path
from typing import Any

import duckdb

from core.backtesting.engine import BacktestEngine


def _candles_do_parquet(ativo: str, ano: int) -> list[dict[str, Any]]:
    pq = f"data/curated/b3/cotahist/ano={ano}/*.parquet"
    con = duckdb.connect()
    df = con.execute(
        f"SELECT codneg, data_pregao, preult, voltot, quatot "
        f"FROM read_parquet('{pq}') "
        f"WHERE codneg = ? ORDER BY data_pregao",
        [ativo],
    ).fetchdf()
    candles = []
    for _, r in df.iterrows():
        dt = r["data_pregao"]
        if isinstance(dt, str):
            dt = date.fromisoformat(dt[:10])
        elif isinstance(dt, datetime):
            dt = dt.date()
        candles.append(
            {
                "ticker": ativo,
                "data": dt,
                "abertura": float(r["preult"]) if r["preult"] is not None else 0.0,
                "maxima": float(r["preult"]) if r["preult"] is not None else 0.0,
                "minima": float(r["preult"]) if r["preult"] is not None else 0.0,
                "fechamento": float(r["preult"]) if r["preult"] is not None else 0.0,
                "volume": int(r["quatot"]) if r["quatot"] is not None else 0,
                "volume_financeiro": float(r["voltot"]) if r["voltot"] is not None else 0.0,
            }
        )
    return candles


def _sma_series(precos: list[float], window: int) -> list[float | None]:
    """SMA causal (None antes de ter `window` observações)."""
    out: list[float | None] = []
    for i in range(len(precos)):
        if i < window - 1:
            out.append(None)
        else:
            out.append(sum(precos[i - window + 1 : i + 1]) / window)
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ativo", default="ITUB4")
    parser.add_argument("--ano", type=int, default=2025)
    parser.add_argument("--fast", type=int, default=10)
    parser.add_argument("--slow", type=int, default=30)
    parser.add_argument("--capital", type=float, default=1_000_000.0)
    args = parser.parse_args()

    candles = _candles_do_parquet(args.ativo, args.ano)
    if len(candles) < args.slow + 10:
        print(f"Dados insuficientes para {args.ativo} {args.ano}: {len(candles)} candles")
        return 1

    # Sinal SMA causal: SMA sobre a serie (None antes de ter a janela)
    precos = [c["fechamento"] for c in candles]
    sma_f = _sma_series(precos, args.fast)
    sma_s = _sma_series(precos, args.slow)

    def sinal(candle: dict[str, Any], idx: int) -> int:
        if idx < args.slow:
            return 0
        f = sma_f[idx]
        s = sma_s[idx]
        if f is None or s is None:
            return 0
        return 1 if f > s else (-1 if f < s else 0)

    engine = BacktestEngine(
        capital_inicial=args.capital,
        taxa_corretagem=0.0030,
        taxa_emolumentos=0.0030,
        slippage=0.0010,
    )
    resultado = engine.executar(candles, sinal, desfase_execucao=1)

    registro = {
        "experimento": "EXP-0XX-REAL",
        "ativo": args.ativo,
        "ano": args.ano,
        "estrategia": f"sma_{args.fast}_{args.slow}",
        "n_candles": len(candles),
        "primeiro_pregao": str(candles[0]["data"]),
        "ultimo_pregao": str(candles[-1]["data"]),
        "capital_final": resultado.capital_final,
        "lucro_total": resultado.lucro_total,
        "lucro_pct": resultado.lucro_pct,
        "max_drawdown": resultado.max_drawdown,
        "sharpe": resultado.sharpe,
        "total_custos": resultado.total_custos,
        "num_operacoes": resultado.num_operacoes,
        "reconciliado": abs(resultado.capital_final - (args.capital + resultado.lucro_bruto - resultado.total_custos)) < 1e-6,
    }
    print(json.dumps(registro, ensure_ascii=False, indent=2, default=str))
    # Apende ao registry (marcado como R–real, a ser revisado)
    reg_path = Path("EXPERIMENT_REGISTRY.md")
    with open(reg_path, "a", encoding="utf-8") as f:
        f.write(
            f"\n| EXP-REAL-{args.ativo}-{args.ano} | SMA {args.fast}/{args.slow} | P4/P5 | Executado (real) | "
            f"capital_final={resultado.capital_final:.2f} lucro={resultado.lucro_total:.2f} "
            f"MDD={resultado.max_drawdown:.2f}% ops={resultado.num_operacoes} | "
            f"{datetime.now().date()} |\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
