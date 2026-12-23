"""Bateria de referencias com estrategias convencionais (V5).

Avalia estrategias com parametros convencionais (SMA 20/50, SMA 50/200,
RSI 14, momentum 20, Buy and Hold) nos mesmos ativos/periodos da EXP-A,
registrando resultados no banco (experimentos ref_*) e gerando tabela
comparativa. Estabelece baseline antes de evoluir combinacoes mais complexas.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime
from typing import Any

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig
from core.research.dados import carregar_candles
from core.research.evolucao import decodificar, Genoma
from core.research.persistencia import LaboratorioDB

_ATIVOS = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

REFERENCIAS: list[tuple[str, Genoma]] = [
    ("sma_cross", Genoma(familia="sma_cross", parametros={"fast": 20, "slow": 50})),
    ("sma_cross_longo", Genoma(familia="sma_cross", parametros={"fast": 50, "slow": 200})),
    ("ema_cross", Genoma(familia="ema_cross", parametros={"fast": 12, "slow": 26})),
    ("rsi", Genoma(familia="rsi", parametros={"window": 14, "sobrelustro": 70.0, "subvendido": 30.0})),
    ("momentum", Genoma(familia="momentum", parametros={"window": 20})),
    ("bollinger", Genoma(familia="bollinger", parametros={"window": 20, "n_std": 2.0})),
    ("macd", Genoma(familia="macd", parametros={"fast": 12, "slow": 26, "sinal": 9})),
    ("buy_hold", Genoma(familia="momentum", parametros={"window": 1})),
]


def _avaliar_referencia(ativo: str, genoma: Genoma, candles: list, cfg: ExecucaoConfig) -> dict[str, Any]:
    n = len(candles)
    corte = n - 60
    treino = candles[:corte]
    teste = candles[corte:]
    funcao, params = decodificar(genoma)
    from core.research.dados import avaliar_estrategia
    m_treino = avaliar_estrategia(treino, funcao, params, cfg)
    m_teste = avaliar_estrategia(teste, funcao, params, cfg)
    return {
        "ativo": ativo,
        "genoma": genoma.chave(),
        "n_treino": len(treino),
        "n_teste": len(teste),
        "treino": {k: m_treino.get(k) for k in ("retorno_liq", "sharpe", "n_operacoes", "mdd", "reconciliado")},
        "teste": {k: m_teste.get(k) for k in ("retorno_liq", "sharpe", "n_operacoes", "mdd", "reconciliado")},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Bateria de referencias convencionais")
    ap.add_argument("--db", default="data/lab_exp_a.db")
    ap.add_argument("--ativos", default=",".join(_ATIVOS))
    ap.add_argument("--ano-ini", type=int, default=2019)
    ap.add_argument("--ano-fim", type=int, default=2022)
    ap.add_argument("--out", default="reports/research/referencias")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    db = LaboratorioDB(args.db)
    resultados: list[dict[str, Any]] = []

    for ativo in ativos:
        candles = carregar_candles(ativo, args.ano_ini, args.ano_fim)
        if len(candles) < 500:
            print(f"{ativo}: dados insuficientes ({len(candles)})")
            continue
        cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
        for nome, genoma in REFERENCIAS:
            r = _avaliar_referencia(ativo, genoma, candles, cfg)
            r["estrategia"] = nome
            resultados.append(r)
            print(json.dumps({"ativo": ativo, "estrategia": nome, "teste_ret": r["teste"]["retorno_liq"]}, default=str))

    # Salva relatorio
    json_path = os.path.join(args.out, "referencias.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"gerado_em": datetime.now().isoformat(), "commit": _commit_atual(), "resultados": resultados}, f, ensure_ascii=False, indent=2, default=str)

    csv_path = os.path.join(args.out, "referencias.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ativo", "estrategia", "treino_ret", "treino_sharpe", "treino_ops", "teste_ret", "teste_sharpe", "teste_ops"])
        for r in resultados:
            w.writerow([
                r["ativo"], r["estrategia"],
                r["treino"]["retorno_liq"], r["treino"]["sharpe"], r["treino"]["n_operacoes"],
                r["teste"]["retorno_liq"], r["teste"]["sharpe"], r["teste"]["n_operacoes"],
            ])

    print(f"\nReferencias salvas em {args.out}/")
    db.fechar()
    return 0


def _commit_atual() -> str:
    try:
        import subprocess
        r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:
        pass
    return "desconhecido"


if __name__ == "__main__":
    raise SystemExit(main())