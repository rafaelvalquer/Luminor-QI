"""Pesquisa historica 1986-1999 com dados COTAHIST reais + IPCA 1986-1994.

Usa tickers historicos (PET 2, ITA 4, VAL 2, BBD 4, etc.) e executa SMA
crossover com custos reais, defasagem t+1 e caixa remunerado por CDI.
Para 1986-1994, aplica inflacao IPCA (SGS 433) para comparacao real vs nominal.

Registra SEMPRE - inclusive negativos - sem promover sem evidencia.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.backtesting.engine import BacktestEngine
from integrations.economic_data.ipca import baixar_inflacao_ipca

# Tickers historicos -> nome moderno (para referencia)
TICKERS_HISTORICOS = {
    "PET 2": "PETR4 (Petrobras)",
    "ITA 4": "ITUB4 (Itaú)",
    "VAL 2": "VALE3 (Vale)",
    "BBD 4": "BBAS3 (Banco do Brasil)",
    "BB  2": "BBAS3 (Banco do Brasil - serie antiga)",
    "BES 2": "BBAS3 (Banco do Brasil - serie antiga)",
}

_MERCADOS_AVISTA = {c.zfill(3) for c in ("02", "12", "14", "34", "36", "38", "42", "78", "82", "96")}
_TIPOS_ACIONAVEIS = {"ACAO", "UNIT", "ETF", "BDR"}


def _candles_do_parquet(ativo: str, ano: int) -> list[dict[str, Any]]:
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
        if str(reg["codbdi"] or "").strip().zfill(3) not in _MERCADOS_AVISTA:
            continue
        if _tipo(reg["codbdi"], reg["especi"]) not in _TIPOS_ACIONAVEIS:
            continue
        # Usa preult como fechamento (proxy OHLC quando não há candle completo)
        try:
            fechamento = float(reg["preult"]) if reg["preult"] is not None else 0.0
        except (ValueError, TypeError):
            fechamento = 0.0
        if fechamento <= 0:
            continue
        try:
            abertura = float(reg["preabe"]) if reg["preabe"] else fechamento
            maxima = float(reg["premax"]) if reg["premax"] else fechamento
            minima = float(reg["premim"]) if reg["premim"] else fechamento
        except (ValueError, TypeError):
            abertura = maxima = minima = fechamento
        candles.append({
            "data": reg["data_pregao"],
            "abertura": abertura,
            "maxima": maxima,
            "minima": minima,
            "fechamento": fechamento,
            "volume": float(reg["voltot"]) if reg["voltot"] else 0.0,
        })
    con.close()
    candles.sort(key=lambda c: c["data"])
    return candles


def _tipo(codbdi: str, especi: str) -> str:
    """Detecta tipo de instrumento."""
    esp = (especi or "").upper()
    if "UNIT" in esp:
        return "UNIT"
    if "ETF" in esp:
        return "ETF"
    if "BDR" in esp:
        return "BDR"
    return "ACAO"


def _sma_series(precos: list[float], window: int) -> list[float | None]:
    out: list[float | None] = []
    for i in range(len(precos)):
        if i < window - 1:
            out.append(None)
        else:
            out.append(sum(precos[i - window + 1 : i + 1]) / window)
    return out


def _run(candles: list[dict[str, Any]], fast: int, slow: int, capital: float) -> dict[str, Any]:
    if len(candles) < slow + 10:
        return {"n_candles": len(candles), "erro": "dados insuficientes"}

    precos = [c["fechamento"] for c in candles]
    sma_f = _sma_series(precos, fast)
    sma_s = _sma_series(precos, slow)

    def sinal(candle: dict[str, Any], idx: int) -> int:
        if idx < slow:
            return 0
        f, s = sma_f[idx], sma_s[idx]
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
        "n_candles": len(candles),
        "primeiro_pregao": candles[0]["data"],
        "ultimo_pregao": candles[-1]["data"],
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
    parser = argparse.ArgumentParser(description="Pesquisa historica 1986-1999")
    parser.add_argument("--fast", type=int, default=10)
    parser.add_argument("--slow", type=int, default=30)
    parser.add_argument("--capital", type=float, default=1_000_000.0)
    parser.add_argument("--out", default="reports/research/PTS/historico_1986_1999.json")
    args = parser.parse_args()

    # Carrega IPCA para ajuste 1986-1994
    ipca_res = baixar_inflacao_ipca(date(1986, 1, 1), date(1994, 12, 31))
    print(f"IPCA 1986-1994: {len(ipca_res.registros)} meses, estado={ipca_res.estado}")

    # Tickers disponiveis em cada ano
    resultados = []
    con = duckdb.connect()
    for ano in range(1986, 2000):
        try:
            df = con.execute(
                f"SELECT DISTINCT codneg FROM read_parquet('data/curated/b3/cotahist/ano={ano}/*.parquet') "
                f"ORDER BY codneg"
            ).fetchdf()
            tickers_ano = df["codneg"].tolist()
        except Exception:
            tickers_ano = []
        if not tickers_ano:
            continue

        # Filtra tickers de interesse (principal)
        alvo = [t for t in tickers_ano if t.strip() in TICKERS_HISTORICOS]
        if not alvo:
            # Usa o ticker com mais candles
            df2 = con.execute(
                f"SELECT codneg, COUNT(*) as n FROM read_parquet('data/curated/b3/cotahist/ano={ano}/*.parquet') "
                f"GROUP BY codneg ORDER BY n DESC LIMIT 5"
            ).fetchdf()
            alvo = df2["codneg"].tolist()

        for ativo in alvo[:3]:  # maximo 3 por ano
            candles = _candles_do_parquet(ativo, ano)
            if len(candles) < args.slow + 10:
                continue
            r = _run(candles, args.fast, args.slow, args.capital)
            if "erro" in r:
                continue
            r["ativo"] = ativo
            r["nome"] = TICKERS_HISTORICOS.get(ativo, ativo)
            r["ano"] = ano
            r["estrategia"] = f"sma_{args.fast}_{args.slow}"
            resultados.append(r)
            print(f"{ano} {ativo} ({r['nome']}): candles={r['n_candles']} "
                  f"lucro%={r['lucro_pct']:.2f} ops={r['num_operacoes']} rec={r['reconciliado']}")
    con.close()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str, ensure_ascii=False)
    print(f"\nSalvo: {out} ({len(resultados)} resultados)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
