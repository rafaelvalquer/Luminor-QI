"""Primeiro experimento quantitativo REAL com dados históricos (B3 COTAHIST).

Uso:
    python -m scripts.experimento_real --ativo ITUB4 --ano 2025 --fast 10 --slow 30
    python -m scripts.experimento_real --todos --ano 2025

Lê candles REAIS do Parquet curado (preços já em R$) e executa o Backtesting
Engine oficial com SMA crossover, custos reais e defasagem t+1.

OHLC real (não simulado): abertura/precisão vêm de PREABE/PREMAX/PREMIN/
PREULT; volume de QUATOT; vol. fin. de VOLTOT. Filtra mercado à vista
(codbdi 02/12/14/34/36/38/42/78/82/96) e, opcionalmente, tipo (ACAO/UNIT/ETF/BDR).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import duckdb

from core.backtesting.engine import BacktestEngine
from core.market_data.instrumentos import candle_de_precos_reais, tipo_instrumento

_MERCADOS_AVISTA = {c.zfill(3) for c in ("02", "12", "14", "34", "36", "38", "42", "78", "82", "96")}
_TIPOS_ACIONAVEIS = {"ACAO", "UNIT", "ETF", "BDR"}


def _candles_do_parquet(
    ativo: str,
    ano: int,
    *,
    somente_avista: bool = True,
    tipos: set[str] | None = None,
) -> list[dict[str, Any]]:
    pq = f"data/curated/b3/cotahist/ano={ano}/*.parquet"
    con = duckdb.connect()
    df = con.execute(
        f"SELECT codbdi, codneg, especi, data_pregao, preabe, premax, premim, preult, "
        f"quatot, voltot, totneg "
        f"FROM read_parquet('{pq}') "
        f"WHERE codneg = ? ORDER BY data_pregao",
        [ativo],
    ).fetchdf()
    candles: list[dict[str, Any]] = []
    for _, r in df.iterrows():
        reg = {
            "codbdi": r["codbdi"],
            "codneg": r["codneg"],
            "especi": r["especi"],
            "data_pregao": str(r["data_pregao"])[:10],
            "preabe": r["preabe"],
            "premax": r["premax"],
            "premim": r["premim"],
            "preult": r["preult"],
            "quatot": r["quatot"],
            "voltot": r["voltot"],
            "totneg": r["totneg"],
        }
        if somente_avista and str(reg["codbdi"] or "").strip().zfill(3) not in _MERCADOS_AVISTA:
            continue
        if tipos is not None and tipo_instrumento(reg["codbdi"], reg["especi"]) not in tipos:
            continue
        c = candle_de_precos_reais(reg)
        if c is None:
            continue
        candles.append(c)
    # Ordena por data; mantém ordem estável
    candles.sort(key=lambda c: c["data"])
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


def _run(candles: list[dict[str, Any]], fast: int, slow: int, capital: float) -> dict[str, Any]:
    precos = [c["fechamento"] for c in candles]
    sma_f = _sma_series(precos, fast)
    sma_s = _sma_series(precos, slow)

    def sinal(candle: dict[str, Any], idx: int) -> int:
        if idx < slow:
            return 0
        f = sma_f[idx]
        s = sma_s[idx]
        if f is None or s is None:
            return 0
        return 1 if f > s else (-1 if f < s else 0)

    engine = BacktestEngine(
        capital_inicial=capital,
        taxa_corretagem=0.0030,
        taxa_emolumentos=0.0030,
        slippage=0.0010,
    )
    resultado = engine.executar(candles, sinal, desfase_execucao=1)
    recon = abs(resultado.capital_final - (capital + resultado.lucro_bruto - resultado.total_custos)) < 1e-6
    return {
        "ativo": candles[0]["ticker"] if candles else "",
        "n_candles": len(candles),
        "primeiro_pregao": candles[0]["data"] if candles else None,
        "ultimo_pregao": candles[-1]["data"] if candles else None,
        "estrategia": f"sma_{fast}_{slow}",
        "capital_final": resultado.capital_final,
        "lucro_total": resultado.lucro_total,
        "lucro_pct": resultado.lucro_pct,
        "max_drawdown": resultado.max_drawdown,
        "sharpe": resultado.sharpe,
        "total_custos": resultado.total_custos,
        "num_operacoes": resultado.num_operacoes,
        "reconciliado": recon,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ativo", default="ITUB4")
    parser.add_argument("--ano", type=int, default=2025)
    parser.add_argument("--fast", type=int, default=10)
    parser.add_argument("--slow", type=int, default=30)
    parser.add_argument("--capital", type=float, default=1_000_000.0)
    parser.add_argument("--todos", action="store_true", help="roda para uma lista de ativos líquidos")
    parser.add_argument("--json", action="store_true", help="imprime JSON em vez de resumo")
    args = parser.parse_args()

    ativos = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"] if args.todos else [args.ativo]
    resultados = []
    for ativo in ativos:
        candles = _candles_do_parquet(ativo, args.ano, somente_avista=True,
                                     tipos=_TIPOS_ACIONAVEIS)
        if len(candles) < args.slow + 10:
            print(f"Dados insuficientes para {ativo} {args.ano}: {len(candles)} candles")
            continue
        resultados.append(_run(candles, args.fast, args.slow, args.capital))

    if args.json:
        print(json.dumps(resultados, ensure_ascii=False, indent=2, default=str))
    else:
        for r in resultados:
            print(
                f"{r['ativo']}: candles={r['n_candles']} "
                f"lucro%={r['lucro_pct']:.2f} MDD={r['max_drawdown']:.2f} "
                f"custos={r['total_custos']:.2f} ops={r['num_operacoes']} "
                f"rec={r['reconciliado']} ({r['primeiro_pregao']}..{r['ultimo_pregao']})"
            )

    # Apende ao registry (marcado como R–real, a ser revisado)
    reg_path = Path("EXPERIMENT_REGISTRY.md")
    with open(reg_path, "a", encoding="utf-8") as f:
        for r in resultados:
            f.write(
                f"\n| EXP-REAL-{r['ativo']}-{args.ano} | SMA {args.fast}/{args.slow} | P4/P5 | "
                f"Executado (real, à vista) | capital_final={r['capital_final']:.2f} "
                f"lucro={r['lucro_total']:.2f} MDD={r['max_drawdown']:.2f}% "
                f"ops={r['num_operacoes']} rec={r['reconciliado']} | "
                f"{datetime.now().date()} |\n"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
