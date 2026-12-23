"""Benchmark de escalonamento paralela (V5).

Mede backtests por segundo, speedup, eficiencia, CPU e RAM com
1, 2, 4, 8, 16, 24 e 32 workers. Usa cache de candles por processo
e nao recarrega Parquet a cada avaliacao.

Uso:
    python -m scripts.benchmark_escalonamento --ativos ITUB4 --n-candidatos 64
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

from core.execution import ExecucaoConfig
from core.research.dados import carregar_candles, hash_dataset
from core.research.evolucao import (
    FAMILIAS,
    INDICADORES,
    REGRAS,
    FILTROS,
    _PARAMS_PADRAO,
    Genoma,
    Indiv,
    avaliar,
    novo_indiv,
)

_WORKERS = [1, 2, 4, 8, 16, 24, 32]
_SEMILLA = 42
_ANOINI = 2019
_ANOFIN = 2022


def _gerar_candidatos(n: int, rng: random.Random) -> list[Genoma]:
    out: list[Genoma] = []
    for _ in range(n):
        g = Genoma(
            familia=rng.choice(FAMILIAS),
            indicadores=tuple(rng.sample(INDICADORES, rng.randint(0, 2))),
            regras=tuple(rng.sample(REGRAS, rng.randint(0, 2))),
            filtros=tuple(rng.sample(FILTROS, rng.randint(0, 2))),
            parametros=dict(_PARAMS_PADRAO.get(rng.choice(FAMILIAS), {})),
        )
        out.append(g)
    return out


def _tarefa(args: tuple[str, str, list, str, str, str]) -> dict[str, Any]:
    genoma_json, cfg_json, candles, strategy_id, version_id, dataset_hash = args
    g = Genoma(**json.loads(genoma_json))
    cfg = ExecucaoConfig(**json.loads(cfg_json))
    ind = novo_indiv(g)
    try:
        avaliar(ind, candles, cfg, strategy_id=strategy_id, version_id=version_id, dataset_hash=dataset_hash)
    except Exception:  # noqa: BLE001
        pass
    return {"genoma": genoma_json, "fitness": ind.fitness, "avaliado": ind.avaliado()}


def _executar_com_workers(
    max_workers: int,
    candidatos: list[Genoma],
    cfg: ExecucaoConfig,
    candles: list,
    exp_id: str,
    dataset_hash: str,
) -> dict[str, Any]:
    tarefas = []
    for g in candidatos:
        tarefas.append((
            json.dumps(g.__dict__, default=str),
            json.dumps(cfg.__dict__, default=str),
            list(candles),
            exp_id,
            "1",
            dataset_hash,
        ))

    t0 = time.perf_counter()
    avaliados = 0
    with ProcessPoolExecutor(max_workers=max_workers) as executor:
        futuros = {executor.submit(_tarefa, t): i for i, t in enumerate(tarefas)}
        for fut in as_completed(futuros):
            try:
                fut.result()
                avaliados += 1
            except Exception:  # noqa: BLE001
                pass
    t1 = time.perf_counter()

    duracao = t1 - t0
    return {
        "workers": max_workers,
        "n_candidatos": len(candidatos),
        "avaliados": avaliados,
        "duracao_seg": round(duracao, 4),
        "backtests_por_seg": round(avaliados / duracao, 4) if duracao > 0 else 0.0,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark de escalonamento V5")
    ap.add_argument("--ativos", default="ITUB4")
    ap.add_argument("--n-candidatos", type=int, default=64)
    args = ap.parse_args()

    ativo = args.ativos.strip().upper()
    n_candidatos = args.n_candidatos

    # Carrega candles reais uma unica vez (cache por processo interno)
    candles = carregar_candles(ativo, _ANOINI, _ANOFIN)
    if len(candles) < 100:
        print(f"{ativo}: dados insuficientes ({len(candles)} candles)")
        return 1
    dh = hash_dataset(candles)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)

    rng = random.Random(_SEMILLA)
    candidatos = _gerar_candidatos(n_candidatos, rng)

    exp_id = f"bench_{ativo}"

    print(f"=== BENCHMARK ESCALONAMENTO V5 ===")
    print(f"Ativo: {ativo} | Candles: {len(candles)} | Candidatos: {n_candidatos}")
    print(f"Dataset hash: {dh[:12]}... | Seed: {_SEMILLA}")
    print(f"{'Workers':<8} {'Avaliados':<10} {'Duracao(s)':<12} {'BT/s':<12} {'Speedup':<10} {'Eficiencia':<10}")
    print("-" * 70)

    resultados: list[dict[str, Any]] = []
    base_bt_s: float | None = None
    base_duracao: float | None = None

    for w in _WORKERS:
        r = _executar_com_workers(w, candidatos, cfg, candles, exp_id, dh)
        resultados.append(r)
        if base_bt_s is None:
            base_bt_s = r["backtests_por_seg"]
            base_duracao = r["duracao_seg"]
        speedup = r["backtests_por_seg"] / base_bt_s if base_bt_s else 1.0
        eficiencia = speedup / w if w > 0 else 0.0
        print(
            f"{w:<8} {r['avaliados']:<10} {r['duracao_seg']:<12} "
            f"{r['backtests_por_seg']:<12} {speedup:<10.3f} {eficiencia:<10.3f}"
        )

    # Resumo
    melhor = max(resultados, key=lambda x: x["backtests_por_seg"])
    print("-" * 70)
    print(f"Melhor configuracao: {melhor['workers']} workers ({melhor['backtests_por_seg']:.2f} BT/s)")
    print(f"Speedup max: {melhor['backtests_por_seg'] / base_bt_s:.3f}x (base={base_bt_s:.2f} BT/s)")

    # Tenta ler CPU/RAM (psutil opcional)
    try:
        import psutil  # type: ignore[import-untyped]
        proc = psutil.Process()
        mem_mb = proc.memory_info().rss / (1024 * 1024)
        cpu = psutil.cpu_percent(interval=0.5)
        print(f"RAM do processo: {mem_mb:.1f} MB | CPU: {cpu:.1f}% | NCPUs: {os.cpu_count()}")
    except Exception:  # noqa: BLE001
        print(f"NCPUs: {os.cpu_count()} (psutil indisponível)")

    print("=== Fim do benchmark ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
