"""Campanha QDL-A — Descoberta Inicial (V6.1).

Executa as 15 famílias experimentais V6 sobre 5 ativos de setores
diferentes, com parâmetros conservadores, comparando contra Buy and Hold
verdadeiro. Preserva todos os resultados (positivos e negativos).

Uso:
    python scripts/campanha_qdl_a.py --ativos ITUB4,WEGE3,PETR4,VALE3,EGIE3 \
        --ano-ini 2015 --ano-fim 2018 --out reports/research/qdl-a
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig
from core.research.dados import carregar_candles, avaliar_estrategia, serie_ohlc
from core.research.estrategias_v6 import (
    ESTRATEGIAS_V6,
    listar_estrategias,
    obter_estrategia,
)

# 5 ativos de setores diferentes (conservador, QDL-A)
ATIVOS_DEFAULT = ["ITUB4", "WEGE3", "PETR4", "VALE3", "EGIE3"]

# Parâmetros conservadores por estratégia (QDL-A)
PARAMS_DEFAULT = {
    "v6_exp_01_reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "v6_exp_02_momentum_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.2},
    "v6_exp_03_reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "v6_exp_04_equilibrio_dinamico": {"janela": 100, "q": 1e-4, "r": 1e-2, "desvio_entrada": 2.0, "desvio_saida": 0.5},
    "v6_exp_05_processo_estocastico": {"janela": 100, "half_life_max": 60, "z_entrada": 2.0, "prob_recuperacao_min": 0.6},
    "v6_exp_06_probabilidade_condicional": {"janela": 60, "horizonte": 5, "vol_janela": 20, "expectativa_min": 0.0, "margem_seguranca": 0.1},
    "v6_exp_07_pares_estatisticos": {"janela": 60, "z_entrada": 2.0, "z_saida": 0.5, "half_life_max": 50},
    "v6_exp_08_forca_relativa_setorial": {"janela": 60, "ranking_limiar": 0.6},
    "v6_exp_09_volatilidade_dinamica": {"janela": 60, "lambda_": 0.94, "vol_entrada_alta": 0.03, "vol_entrada_baixa": 0.01, "z_entrada": 1.5},
    "v6_exp_10_regimes_mercado": {"janela": 100, "k": 3, "z_entrada": 1.5},
    "v6_exp_11_regressao_probabilistica": {"janela": 60, "alfa": 0.5, "limiar": 0.55},
    "v6_exp_13_expressao_simbolica": {"z_entrada": 1.5},
    "v6_exp_14_hibrido_kalman_reversao": {"janela": 100, "q": 1e-4, "r": 1e-2, "z_entrada": 2.0, "vol_min": 1e-4},
    "v6_exp_14_hibrido_garch_momentum": {"janela": 60, "mom_horizonte": 20, "vol_limiar": 0.02, "sharpe_min": 0.1},
    "v6_exp_15_adaptativo_nao_operar": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}


def buy_and_hold_retorno(candles):
    if len(candles) < 2:
        return 0.0
    p0 = candles[0].fechamento
    p1 = candles[-1].fechamento
    if p0 <= 0:
        return 0.0
    return (p1 - p0) / p0


def avaliar_buy_and_hold(candles, cfg):
    ret = buy_and_hold_retorno(candles)
    return {
        "retorno_liq": ret,
        "patrimonio_final": cfg.capital_inicial * (1 + ret),
        "sharpe": 0.0,
        "sortino": 0.0,
        "mdd": 0.0,
        "custos_total": 0.0,
        "custos_pct": 0.0,
        "n_operacoes": 0.0,
        "n_trades": 0.0,
        "pnl_ledger": 0.0,
        "profit_factor": 0.0,
        "reconciliado": 1.0,
        "rejeitadas": 0.0,
        "alertas": 0.0,
        "retornos_diarios": [],
        "capital_inicial": cfg.capital_inicial,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-A — Descoberta Inicial V6")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--ano-ini", type=int, default=2015)
    ap.add_argument("--ano-fim", type=int, default=2018)
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-a")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    resultados = {
        "campanha": "QDL-A",
        "gerado_em": datetime.now().isoformat(),
        "periodo": f"{args.ano_ini}-{args.ano_fim}",
        "ativos": ativos,
        "estrategias": listar_estrategias(),
        "resultados": {},
    }

    for ativo in ativos:
        print(f"\n{'='*60}\nATIVO {ativo} ({args.ano_ini}-{args.ano_fim})")
        try:
            candles = carregar_candles(ativo, args.ano_ini, args.ano_fim)
            if len(candles) < 252:
                print(f"  {ativo}: dados insuficientes ({len(candles)} candles), pulando.")
                continue
            # corte 70% treino / 30% teste final (holdout intocado)
            corte = int(len(candles) * 0.7)
            treino = candles[:corte]
            teste = candles[corte:]
            print(f"  {ativo}: {len(candles)} candles | treino={len(treino)} teste={len(teste)}")

            bh = avaliar_buy_and_hold(teste, cfg)
            res_ativo = {"buy_and_hold": bh, "estrategias": {}}
            print(f"  BUY&HOLD: retorno={bh['retorno_liq']:.4f} ({bh['retorno_liq']*100:.2f}%)")

            for nome in listar_estrategias():
                funcao = obter_estrategia(nome)
                params = PARAMS_DEFAULT.get(nome, {})
                try:
                    m = avaliar_estrategia(
                        teste, funcao, params, cfg,
                        historico_candles=treino,
                        strategy_id=f"qdl-a:{nome}", version_id="1",
                    )
                    res_ativo["estrategias"][nome] = m
                    sup = ">" if m["retorno_liq"] > bh["retorno_liq"] else "<"
                    print(
                        f"  {nome:45s} ret={m['retorno_liq']: .4f} "
                        f"sharpe={m['sharpe']: .2f} ops={int(m['n_operacoes'])} "
                        f"mdd={m['mdd']: .4f} {sup} B&H"
                    )
                except Exception as exc:
                    res_ativo["estrategias"][nome] = {"erro": str(exc)}
                    print(f"  {nome:45s} ERRO {exc}")
            resultados["resultados"][ativo] = res_ativo
        except Exception as exc:
            print(f"  {ativo}: ERRO GERAL {exc}")
            resultados["resultados"][ativo] = {"erro": str(exc)}

    # consolida ranking
    json_path = os.path.join(args.out, "qdl_a_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_a_relatorio.md")
    linhas = [
        "# Campanha QDL-A — Descoberta Inicial (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Período: {args.ano_ini}-{args.ano_fim}",
        f"Ativos: {', '.join(ativos)}",
        f"Estratégias: {len(listar_estrategias())}",
        "",
        "## Resultado por ativo (teste final, holdout 30%)",
        "",
        "| Ativo | Estratégia | Retorno Liq | Sharpe | MDD | Ops | vs B&H |",
        "|-------|------------|-------------|--------|-----|-----|--------|",
    ]
    for ativo in ativos:
        ra = resultados["resultados"].get(ativo, {})
        bh = ra.get("buy_and_hold", {})
        bh_ret = bh.get("retorno_liq", 0.0) if "erro" not in ra else 0.0
        for nome, m in (ra.get("estrategias") or {}).items():
            if "erro" in m:
                continue
            sup = "SUPERA" if m["retorno_liq"] > bh_ret else "abaixo"
            linhas.append(
                f"| {ativo} | {nome} | {m['retorno_liq']:.4f} | {m['sharpe']:.2f} | "
                f"{m['mdd']:.4f} | {int(m['n_operacoes'])} | {sup} |"
            )
    linhas.append("")
    linhas.append("## Buy and Hold (referência)")
    for ativo in ativos:
        ra = resultados["resultados"].get(ativo, {})
        bh = ra.get("buy_and_hold", {})
        if "erro" not in bh:
            linhas.append(f"- {ativo}: {bh['retorno_liq']:.4f} ({bh['retorno_liq']*100:.2f}%)")
    linhas.append("")
    linhas.append("## Metodologia")
    linhas.append("- Sinais causais (apenas dados até o índice i).")
    linhas.append("- MotorExecucao: custos 0,3% corretagem + 0,3% emolumentos + 0,1% slippage/lado.")
    linhas.append("- Holdout final 30% intocado durante a escolha de parâmetros.")
    linhas.append("- Não há promoção de estratégias; apenas registro de evidência.")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
