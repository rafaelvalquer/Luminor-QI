"""Ampliacao progressiva de trials: 15 -> 100 -> 500 -> 1000 por estrategia.

Orcamento computacional: 5 ativos x 4 estrategias x 4 niveis. Convencao
registrada por nivel. A selecao de parametros usa apenas o treino; o teste
final (2025-2026) e avaliado apos a otimizacao, sem reutilizacao para
escolha. A execucao usa 16 processos workers (padrao) com TPE batch-parallel.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution.engine import ExecucaoConfig
from scripts.camp_pts_optima import ATIVOS_5, E_STRAT, TESTE, TREINO, _executar, _tune_parallel

NIVEIS_PADRAO = [15, 100, 500, 1000]
ESTRATEGIAS_LISTA = ["sma_cross_adx", "breakout", "turtle_trading", "donchian_breakout"]


def _salvar(out, resultados):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(resultados, f, indent=2, default=str)
    os.replace(tmp, out)


def _parse_lista(val):
    return [x.strip() for x in val.split(",") if x.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=16,
                        help="processos workers paralelos (padrao: 16)")
    parser.add_argument("--levels", default=",".join(str(x) for x in NIVEIS_PADRAO),
                        help="trials por nivel, separados por virgula")
    parser.add_argument("--strategies", default=",".join(ESTRATEGIAS_LISTA),
                        help="estrategias, separadas por virgula")
    parser.add_argument("--out", default=os.path.join(ROOT, "reports", "research", "PTS", "pts_optima_ambiente.json"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--resume", action="store_true",
                        help="manter resultados existentes e pular pares estrategia/trials ja concluidos")
    args = parser.parse_args()

    niveis = [int(x) for x in args.levels.split(",") if x.strip()]
    nomes = _parse_lista(args.strategies)
    if not niveis or not nomes:
        print("Nenhum nivel ou estrategia selecionado.", flush=True)
        return 2

    from scripts.camp_pts_motor import _carregar_series
    series_train = _carregar_series(ATIVOS_5, *TREINO)
    series_test = _carregar_series(ATIVOS_5, *TESTE)
    print(f"Treino: {len(series_train)} ativos | Teste: {len(series_test)} ativos | "
          f"workers={args.workers} niveis={niveis}", flush=True)

    cfg = ExecucaoConfig(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0003, taxa_emolumentos=0.0003,
        slippage=0.001, fator_alocacao=0.20, stop_pct=0.0, alvo_pct=0.0, desfase_execucao=1,
    )

    resultados = []
    if args.resume and os.path.exists(args.out):
        try:
            with open(args.out, encoding="utf-8") as f:
                resultados = json.load(f)
            print(f"Retomando: {len(resultados)} registros existentes", flush=True)
        except Exception as exc:
            print(f"ERRO ao ler {args.out}: {exc}", flush=True)
            return 2

    for nome in nomes:
        if nome not in E_STRAT:
            print(f"  {nome}: nao em E_STRAT, ignorado", flush=True)
            continue
        print(f"\n=== {nome} ===", flush=True)
        for n_trials in niveis:
            ja = any(
                r.get("estrategia") == nome and r.get("trials") == n_trials
                and "erro" not in r and r.get("treino") is not None
                for r in resultados
            )
            if ja:
                print(f"  trials={n_trials}: ja concluido, pulando", flush=True)
                continue
            print(f"  trials={n_trials}", flush=True)
            try:
                best_opt, best_train, _study = _tune_parallel(
                    nome, series_train, cfg, n_trials,
                    workers=args.workers, seed=args.seed,
                )
                r = _executar(series_test, nome, best_opt, cfg)
                resultados.append({
                    "estrategia": nome, "trials": n_trials,
                    "best_params_optuna": best_opt,
                    "params_estrategia": E_STRAT[nome](best_opt),
                    "treino": best_train,
                    "teste_status": r["status"],
                    "teste": r["retorno"],
                    "ordens_teste": r["ordens"],
                    "detalhe": r["detalhe"],
                })
                print(f"    treino={best_train:+.2%} teste={r['retorno'] if r['retorno'] is not None else 'N/A'} "
                      f"ordens={r['ordens']} status={r['status']}", flush=True)
            except Exception as exc:
                print(f"    ERRO: {exc}", flush=True)
                resultados.append({"estrategia": nome, "trials": n_trials, "erro": str(exc)})
            _salvar(args.out, resultados)

    print(f"\nSalvo: {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
