"""Pesquisa quantitativa REAL com dados B3 (COTAHIST) e walk-forward + Optuna.

Para cada ativo (P líquido), lê precos reais do Parquet curado, calcula retornos,
roda `pesquisa_walkforward` (otimiza no treino via Optuna, testa por janela,
teste final intocado) e registra a melhor versao no Knowledge Engine de forma
idempotente (por hash de conteudo, ja implementado).

Uso:
    python -m scripts.pesquisa_real --ativo ITUB4 --ano-ini 2015 --ano-fim 2025
    python -m scripts.pesquisa_real --ativos ITUB4,BBAS3,PETR4 --janela-treino 252 --janela-teste 60

Nao seleciona por retorno bruto: otimiza metrica liquida (sharpe) no treino e
reporta teste/teste-intocado. Resultados negativos sao preservados.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from typing import Any, Sequence

import duckdb

from core.knowledge_engine.engine import KnowledgeEngine
from core.research.optimizacao import pesquisa_walkforward

_ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]


def _precos_do_parquet(ativo: str, ano_ini: int, ano_fim: int) -> list[tuple[date, float]]:
    """Le precos (fechamento) reais do Parquet curado, ordenados por data."""
    cfg = duckdb.connect()
    pares: list[tuple[date, float]] = []
    for ano in range(ano_ini, ano_fim + 1):
        pq = f"data/curated/b3/cotahist/ano={ano}/*.parquet"
        try:
            df = cfg.execute(
                f"SELECT data_pregao, preult FROM read_parquet('{pq}') "
                f"WHERE codneg = ? ORDER BY data_pregao",
                [ativo],
            ).fetchdf()
        except Exception:
            continue
        for _, r in df.iterrows():
            try:
                d = date.fromisoformat(str(r["data_pregao"])[:10])
            except ValueError:
                continue
            p = float(r["preult"]) if r["preult"] is not None else 0.0
            if p > 0:
                pares.append((d, p))
    # dedup por data (ultimo preço)
    por_data: dict[date, float] = {}
    for d, p in pares:
        por_data[d] = p
    return sorted(por_data.items())


def _retornos(pares: list[tuple[date, float]]) -> list[float]:
    rets = []
    for i in range(1, len(pares)):
        prev = pares[i - 1][1]
        rets.append((pares[i][1] - prev) / prev if prev > 0 else 0.0)
    return rets


def _metricas_sinais(serie: Sequence[float], lim_up: float, lim_down: float, custo: float) -> dict[str, float]:
    # series de retornos posicionados com sinal de (i-1), custo em trocas
    pos = 0
    rets: list[float] = [0.0]
    for i in range(1, len(serie)):
        prev = serie[i - 1]
        alvo = 1 if prev > lim_up else (-1 if prev < lim_down else 0)
        if alvo != pos:
            # custo ao trocar (nao entra/sai sem perder o retorno do periodo)
            rets.append(-custo)
            pos = alvo
        # posicao sobre o retorno i (retorno do ativo no periodo i)
        rets.append(pos * serie[i])
    # metricas basicas (reusa do research)
    from core.research.optimizacao import metricas as _m

    return _m(rets)


def _espaco() -> dict[str, tuple[object, ...]]:
    return {
        "l": ("float", 0.0, 0.02),
        "s": ("float", -0.02, 0.0),
    }


def pesquisar_ativo(ativo: str, ano_ini: int, ano_fim: int, ke: KnowledgeEngine,
                   janela_treino: int, janela_teste: int, n_trials: int) -> dict[str, Any]:
    pares = _precos_do_parquet(ativo, ano_ini, ano_fim)
    if len(pares) < janela_treino + janela_teste + 60:
        return {"ativo": ativo, "erro": f"dados insuficientes ({len(pares)} precos)"}
    serie = _retornos(pares)
    teste_intocado = serie[-janela_teste:] if len(serie) > janela_teste else serie[-30:]
    serie_entrenada = serie[:-janela_teste] if len(serie) > janela_teste else serie
    res = pesquisa_walkforward(
        serie_entrenada,
        _espaco(),
        lambda p, t: _metricas_sinais(t, float(p.get("l", 0)), float(p.get("s", 0)), 0.0060).get("sharpe", 0.0),
        lambda p, t: _metricas_sinais(t, float(p.get("l", 0)), float(p.get("s", 0)), 0.0060),
        janela_treino=janela_treino,
        janela_teste=janela_teste,
        passo=janela_teste,
        n_trials=n_trials,
        teste_intocado=teste_intocado,
        semilla=42,
    )
    params = res.melhores_por_janela[-1] if res.melhores_por_janela else {}
    # Registra no Knowledge Engine (idempotente por hash de conteudo)
    reg = ke.registrar_estrategia(
        f"momentum_limiares_{ativo}",
        f"Reversao/momentum por limiares l/s em {ativo} (walk-forward)",
        "momentum_limiares",
        ativo=ativo,
        setor=None,
    )
    sid = reg.strategy_id
    reg_v = ke.registrar_versao(
        sid,
        params,
        {"tipo": "limiares_retorno", "l": "up", "s": "down"},
        {"sharpe_teste_media": res.metrica_teste_media,
         "overfitting": res.overfitting_estimado,
         "estabilidade": res.estabilidade},
        date.today(),
        "pesquisa_real_walkforward_optuna",
        observacoes=f"janelas={len(res.janelas)}; teste_intocado={bool(teste_intocado)}",
    )
    return {
        "ativo": ativo,
        "n_precos": len(pares),
        "janelas": len(res.janelas),
        "params_ultima_janela": params,
        "metrica_teste_media": res.metrica_teste_media,
        "overfitting_estimado": res.overfitting_estimado,
        "estabilidade": res.estabilidade,
        "teste_intocado": res.teste_intocado,
        "strategy_id": sid,
        "versao": reg_v.versao,
        "alertas": res.alertas,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ativos", default=",".join(_ATIVOS_DEFAULT))
    ap.add_argument("--ano-ini", type=int, default=2015)
    ap.add_argument("--ano-fim", type=int, default=2025)
    ap.add_argument("--janela-treino", type=int, default=252)
    ap.add_argument("--janela-teste", type=int, default=60)
    ap.add_argument("--trials", type=int, default=50)
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    ke = KnowledgeEngine()
    resultados = []
    for ativo in ativos:
        try:
            r = pesquisar_ativo(ativo, args.ano_ini, args.ano_fim, ke,
                                args.janela_treino, args.janela_teste, args.trials)
        except Exception as exc:  # noqa: BLE001
            r = {"ativo": ativo, "erro": str(exc)}
        resultados.append(r)
        print(json.dumps(r, ensure_ascii=False, default=str))
    # Sumariza
    ok = [r for r in resultados if "erro" not in r]
    print("\n=== Resumo ===")
    print(f"ativos={len(resultados)} ok={len(ok)} erros={len(resultados)-len(ok)}")
    if ok:
        import statistics
        sh = [r["metrica_teste_media"] for r in ok if r["metrica_teste_media"] is not None]
        if sh:
            print(f"media sharpe teste={statistics.mean(sh):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
