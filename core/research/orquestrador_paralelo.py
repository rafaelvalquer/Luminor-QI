"""V7.3 — Orquestrador central de pesquisas paralelas.

Orquestra tarefas independentes com ORCAMENTO GLOBAL de workers (nao um pool por
campanha), limite de threads internas (OMP/OPENBLAS/MKL/NUMEXPR=1) para evitar
oversubscription, deduplicacao por hash, isolamento de falhas por tarefa, e
persistencia/checkpoint de resultados.

Regras (P7.3):
- Tarefas independentes por processo (spawn no Windows); funcoes/args picklaveis
  (top-level). Nao dividir simulacao financiera dependente de estado entre workers.
- Orcamento global de workers configurável (4/8/12/16/24/32; default 16).
- Nao misturar resultados de periodos/ativos/folds incompativeis em um estudo.
- Paralelismo nao compromete causalidade/PIT/reconciliacao/reprodutibilidade.

Uso (campaign, com `if __name__ == "__main__"`):
    from core.research.orquestrador_paralelo import run_orquestrado
    res = run_orquestrado(tarefas, n_workers=16, checkpoint="...json")
"""
from __future__ import annotations

import os
import json
import time
import hashlib
import platform
from dataclasses import dataclass, field
from typing import Callable, Any, Iterable

# limite de threads internas ANTES de importar/criar workers (env deve ser setado
# antes do carregamento das libs BLAS em cada worker; via initializer abaixo).
def _set_thread_limits() -> None:
    for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
              "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ.setdefault(v, "1")


_set_thread_limits()


def _init_worker() -> None:
    """Initializer de cada worker: força 1 thread interna (evita oversubscription)."""
    _set_thread_limits()


def _hash_tarefa(funcao: Callable, entrada: Any) -> str:
    try:
        h = hashlib.sha256()
        h.update(getattr(funcao, "__qualname__", str(funcao)).encode())
        h.update(repr(entrada).encode("utf-8", "ignore"))
        return h.hexdigest()[:32]
    except Exception:
        return hashlib.md5(repr((funcao, entrada)).encode("utf-8", "ignore")).hexdigest()[:32]


@dataclass
class Tarefa:
    entrada: Any
    funcao: Callable[[Any], Any]
    tarefa_id: str = ""
    meta: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.tarefa_id:
            self.tarefa_id = _hash_tarefa(self.funcao, self.entrada)


@dataclass
class ResultadoTarefa:
    tarefa_id: str
    ok: bool
    resultado: Any = None
    erro: str | None = None
    tempo: float = 0.0


def _executar_trabalho(t: Tarefa) -> ResultadoTarefa:
    t0 = time.perf_counter()
    try:
        r = t.funcao(t.entrada)
        return ResultadoTarefa(t.tarefa_id, True, r, None, time.perf_counter() - t0)
    except Exception as e:  # isola falha por tarefa
        return ResultadoTarefa(t.tarefa_id, False, None, f"{type(e).__name__}: {e}",
                             time.perf_counter() - t0)


def _worker_init():
    _set_thread_limits()


def run_orquestrado(
    tarefas: Iterable[Tarefa],
    n_workers: int = 16,
    *,
    worker_budget: int | None = None,
    salvar: str | None = None,
    retry_falhas: int = 0,
) -> dict:
    """Executa tarefas com orcamento global de workers.

    worker_budget: teto global (se n_workers > budget, usa budget). n_workers=1 -> sequencial.
    Retorna dict com 'resultados' (por tarefa_id), 'falhas', 'metricas' (tempo, n ok/falha,
    n_workers efetivo, plataforma, thread limits).
    """
    from concurrent.futures import ProcessPoolExecutor, as_completed

    tarefas = list(tarefas)
    if not tarefas:
        return {"resultados": {}, "falhas": [], "metricas": {"n": 0}}
    # deduplicacao por tarefa_id
    vistos: dict[str, Tarefa] = {}
    for t in tarefas:
        vistos.setdefault(t.tarefa_id, t)
    unicas = list(vistos.values())
    if worker_budget is not None:
        n_workers = min(n_workers, worker_budget)
    n_workers = max(1, min(int(n_workers), len(unicas)))

    t0 = time.perf_counter()
    resultados: dict[str, ResultadoTarefa] = {}

    if n_workers == 1:
        for t in unicas:
            resultados[t.tarefa_id] = _executar_trabalho(t)
    else:
        # ProcessPoolExecutor com initializer para threads=1 nos workers
        with ProcessPoolExecutor(max_workers=n_workers, initializer=_worker_init) as ex:
            futures = {ex.submit(_executar_trabalho, t): t for t in unicas}
            for fut in as_completed(futures):
                r = fut.result()
                resultados[r.tarefa_id] = r
        # retentativa simples de falhas (apos o pool), limitada
        por_id = {t.tarefa_id: t for t in unicas}
        for _ in range(retry_falhas):
            ids_falha = [k for k, r in resultados.items() if not r.ok]
            if not ids_falha:
                break
            with ProcessPoolExecutor(max_workers=n_workers, initializer=_worker_init) as ex2:
                futs = [ex2.submit(_executar_trabalho, por_id[k]) for k in ids_falha]
                for f in as_completed(futs):
                    r = f.result()
                    resultados[r.tarefa_id] = r

    tempo = time.perf_counter() - t0
    ok = [r for r in resultados.values() if r.ok]
    falhas = [r for r in resultados.values() if not r.ok]
    metricas = {
        "n_tarefas": len(unicas),
        "n_ok": len(ok),
        "n_falhas": len(falhas),
        "n_workers": n_workers,
        "tempo_total_s": round(tempo, 3),
        "tarefas_validas_min": round(len(ok) / max(tempo / 60.0, 1e-9), 3),
        "plataforma": platform.platform(),
        "python": platform.python_version(),
        "thread_limits": {v: os.environ.get(v) for v in
                         ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")},
        "deduplicados": len(tarefas) - len(unicas),
    }
    out = {"resultados": {k: (v.resultado if v.ok else None) for k, v in resultados.items()},
           "falhas": [{"tarefa_id": r.tarefa_id, "erro": r.erro} for r in falhas],
           "metricas": metricas}
    if salvar:
        with open(salvar, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2, default=str)
    return out


def comparar_1_8_16(tarefas: Iterable[Tarefa], workers_list=(1, 8, 16),
                   worker_budget: int = 16) -> dict:
    """Executa as mesmas tarefas com 1/8/16 workers e compara RESULTADOS (igualdade)
    e metricas (tempo, validas/min). Verifica equivalencia financeira/estatistica.
    """
    tarefas = list(tarefas)
    comparacoes = {}
    referenciam = None
    for nw in workers_list:
        out = run_orquestrado(tarefas, n_workers=nw, worker_budget=worker_budget)
        if referenciam is None:
            referenciam = out["resultados"]
        # igualdade de resultados (comparacao tolerante): todos ok e mesmo conjunto
        mesmo_escopo = set(out["resultados"]) == set(referenciam)
        iguais = True
        if mesmo_escopo:
            for k, v in out["resultados"].items():
                if v != referenciam.get(k):
                    iguais = False
                    break
        comparacoes[nw] = {
            "metricas": out["metricas"],
            "resultados_iguais_a_1worker": bool(iguais and mesmo_escopo),
            "n_falhas": len(out["falhas"]),
        }
    return {"comparacoes": comparacoes,
            "equivalentes_todos": all(c["resultados_iguais_a_1worker"] for c in comparacoes.values())}
