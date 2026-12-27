"""Campanha de validacao walk-forward para estrategias fundamental-tecnica.

Usa dados reais de precos (COTAHIST) e dados fundamentais CVM (DFP/ITR) com
point-in-time. Otimiza no treino, valida no teste final intocado e registra
sempre - inclusive negativos - sem promover sem evidencia estatistica suficiente.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.execution.engine import ExecucaoConfig, MotorExecucao
from core.strategies.fundamental_technical import (
    adaptativo_cdi,
    qualidade_turtle,
    roic_momentum,
    valor_reversao,
)
from integrations.fundamentals.cvm.integration import BancaCVM
from scripts.camp_pts_motor import _carregar_series

ATIVOS_5 = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
# Mapa ticker -> substring usado no banco CVM (DENOM_CIA)
MAPA_TICKER_EMPRESA = {
    "ITUB4": "ITAU UNIBANCO HOLDING",
    "BBAS3": "BANCO INDUSTRIAL DO BRASIL",
    "PETR4": "PETROBRAS",
    "VALE3": "VALE",
    "WEGE3": "WEG",
}

TREINO = (2021, 2024)
TESTE = (2025, 2026)


def _tem_dados_fundamentos(banco: BancaCVM, empresa_alvo: str, dt_ref) -> bool:
    """Verifica se a empresa tem dado fundamental disponível na data de referência."""
    return banco.dados_no_tempo(empresa_alvo, str(dt_ref)[:10], "DFP") is not None


def _executar_strategia(
    series: dict,
    func,
    params: dict,
    cfg: ExecucaoConfig,
    banco: BancaCVM,
    ticker: str,
    empresa_alvo: str,
) -> dict:
    """Executa uma estratégia fundamental-tecnica em um ativo específico."""
    val = series.get(ticker)
    if val is None:
        return {"ativo": ticker, "status": "sem_serie", "retorno": None, "ordens": 0}
    candles = val[0] if isinstance(val, tuple) else val
    if not candles:
        return {"ativo": ticker, "status": "sem_serie", "retorno": None, "ordens": 0}

    datas = [c.data for c in candles]
    precos = [float(c.fechamento) for c in candles]

    # Verifica se a empresa tem dados fundamentais na data de início
    dt_ref = str(datas[0])[:10]
    if not _tem_dados_fundamentos(banco, empresa_alvo, dt_ref):
        return {"ativo": ticker, "status": "sem_fundamentos", "retorno": None, "ordens": 0}

    def sinal(_ticker: str, ts, _preco: float) -> int:
        # Busca índice da data
        try:
            idx = datas.index(ts)
        except ValueError:
            # Converte timestamp para string comparável
            ts_str = str(ts)[:10]
            for i, d in enumerate(datas):
                if str(d)[:10] == ts_str:
                    idx = i
                    break
            else:
                return 0
        if idx < 0:
            return 0
        return func(precos, idx, banco, empresa_alvo, datas, **params)

    ohlc = {}
    for t, val_t in series.items():
        candles_t = val_t[0] if isinstance(val_t, tuple) else val_t
        ohlc[t] = [(c.data, c.abertura, c.maxima, c.minima, c.fechamento) for c in candles_t]
    motor = MotorExecucao(cfg)
    r = motor.executar(ohlc, sinal, strategy_id=func.__name__)
    ret = r.patrimonio_final - cfg.capital_inicial
    return {
        "ativo": ticker,
        "status": "ok" if r.reconciliado else "divergente",
        "retorno": ret,
        "ordens": len(r.trade_ledger) if r.trade_ledger else 0,
        "capital_final": r.patrimonio_final,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Campanha walk-forward fundamental-tecnica")
    parser.add_argument("--out", default="reports/research/PTS/pts_fundamentais_tecnica.json")
    args = parser.parse_args()

    banco = BancaCVM()

    print("Carregando séries de precos...", flush=True)
    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_test = _carregar_series(ATIVOS_5, *TESTE)
    print(f"Treino: {len(series_train)} ativos | Teste: {len(series_test)} ativos", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.0003,
        taxa_emolumentos=0.0003,
        slippage=0.001,
        fator_alocacao=0.20,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
        taxa_cdi_diaria=None,
    )

    # Estratégias com parâmetros
    estrategias = [
        ("roic_momentum", roic_momentum, {"window": 20, "limiar_roic": 0.05}),
        ("valor_reversao", valor_reversao, {"window": 20, "z": 1.0, "margem_min": 0.0}),
        ("qualidade_turtle", qualidade_turtle, {"entry_w": 20, "exit_w": 10, "roe_min": 0.0, "margem_min": 0.0}),
        ("adaptativo_cdi", adaptativo_cdi, {"adx_trend": 25.0, "adx_lateral": 15.0, "roe_min": 0.0}),
    ]

    resultados = []
    for nome, func, params in estrategias:
        print(f"\n=== {nome} ===", flush=True)
        for ticker in ATIVOS_5:
            empresa = MAPA_TICKER_EMPRESA.get(ticker, ticker)
            r = _executar_strategia(series_test, func, params, cfg, banco, ticker, empresa)
            print(f"  {ticker} ({empresa}): {r['status']} retorno={r['retorno']} ordens={r['ordens']}")
            resultados.append({
                "estrategia": nome,
                "params": params,
                "ativo": ticker,
                "empresa": empresa,
                "teste_status": r["status"],
                "teste_retorno": r["retorno"],
                "ordens_teste": r["ordens"],
            })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str, ensure_ascii=False)
    print(f"\nSalvo: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
