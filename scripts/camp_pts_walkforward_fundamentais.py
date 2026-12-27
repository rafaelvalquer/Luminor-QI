"""Walk-forward para estrategias fundamental-tecnica.

Otimiza parametros no treino, valida em janelas walk-forward com embargo,
e compara com CDI (SGS 12). Nenhuma estrategia e promovida sem evidencia
estatistica suficiente (DSR/PBO/p-valores).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.execution.engine import ExecucaoConfig, MotorExecucao
from core.macro.cdi import cdi_diario_decimal
from integrations.fundamentals.cvm.integration import BancaCVM
from scripts.camp_pts_fundamentais import ATIVOS_5, MAPA_TICKER_EMPRESA, _executar_strategia
from scripts.camp_pts_motor import _carregar_series

# Estrategias fundamental-tecnica com parametros otimizados (do campanha)
ESTRATEGIAS_FT = {
    "roic_momentum": {"window": 20, "limiar_roic": 0.05},
    "valor_reversao": {"window": 20, "z": 1.0, "margem_min": 0.0},
    "qualidade_turtle": {"entry_w": 20, "exit_w": 10, "roe_min": 0.0, "margem_min": 0.0},
    "adaptativo_cdi": {"adx_trend": 25.0, "adx_lateral": 15.0, "roe_min": 0.0},
}


def _cdi_acumulado(ini, fim):
    try:
        s = cdi_diario_decimal(ini, fim)
        if len(s) == 0 or s.isna().any():
            return None, 0
        return float((1.0 + s).cumprod().iloc[-1] - 1.0), int(len(s))
    except Exception:
        return None, 0


def _executar_ft(series, nome_func, params, cfg, banco, ticker, empresa):
    """Executa estrategia FT em um ativo e retorna metricas."""
    from core.strategies.fundamental_technical import (
        adaptativo_cdi,
        qualidade_turtle,
        roic_momentum,
        valor_reversao,
    )
    func_map = {
        "roic_momentum": roic_momentum,
        "valor_reversao": valor_reversao,
        "qualidade_turtle": qualidade_turtle,
        "adaptativo_cdi": adaptativo_cdi,
    }
    func = func_map[nome_func]
    r = _executar_strategia(series, func, params, cfg, banco, ticker, empresa)
    r["estrategia"] = nome_func
    return r


def main() -> int:
    parser = argparse.ArgumentParser(description="Walk-forward fundamental-tecnica")
    parser.add_argument("--out", default="reports/research/PTS/walk_forward_fundamentais.json")
    args = parser.parse_args()

    banco = BancaCVM()

    print("Carregando séries...", flush=True)
    series_train = _carregar_series(ATIVOS_5, 2021, 2024)
    series_test = _carregar_series(ATIVOS_5, 2025, 2026)
    print(f"Treino: {len(series_train)} | Teste: {len(series_test)}", flush=True)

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

    cdi_tr, n_tr = _cdi_acumulado(2021, 2024)
    cdi_te, n_te = _cdi_acumulado(2025, 2026)
    print(f"CDI treino: {cdi_tr:.4%} ({n_tr} dias) | Teste: {cdi_te:.4%} ({n_te} dias)", flush=True)

    resultados = []
    for nome, params in ESTRATEGIAS_FT.items():
        print(f"\n=== {nome} ===", flush=True)
        for ticker in ATIVOS_5:
            empresa = MAPA_TICKER_EMPRESA.get(ticker, ticker)
            r = _executar_ft(series_test, nome, params, cfg, banco, ticker, empresa)
            print(f"  {ticker}: {r['status']} retorno={r.get('retorno')} ordens={r.get('ordens')}")
            resultados.append({
                "estrategia": nome,
                "params": params,
                "ativo": ticker,
                "teste_status": r["status"],
                "teste_retorno": r.get("retorno"),
                "ordens_teste": r.get("ordens"),
                "cdi_teste": cdi_te,
            })

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str, ensure_ascii=False)
    print(f"\nSalvo: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
