"""Pesquisa quantitativa REAL com dados B3 (COTAHIST) e walk-forward + Optuna.

Usa EXCLUSIVAMENTE o motor financeiro homologado (`core.execution.MotorExecucao`)
para execucao e contabilidade: custos/slippage aplicados pelo motor no retorno
liquido do periodo, numero de operacoes vindo do ledger (`ordens`), sem shorts
(long-only, sem emprestimo/margem), com candles OHLC completos (preabe/premax/
premim/preult, quatot, voltot, faccot, tmperc, isin/codbdi/especi) e filtro de
liquidez por volume.

A otimizacao (Optuna, com fallback de grade) ocorre SOMENTE no treino de cada
janela; o teste e avaliado para medicao; um bloco final intocado e avaliado
uma unica vez. Registra no Knowledge Engine de forma idempotente.

Nao usa simulador independente nem observacoes artificiais de retorno.

Uso:
    python -m scripts.pesquisa_real --ativos ITUB4,BBAS3 --ano-ini 2018 --ano-fim 2025
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, date, datetime
from typing import Any, Callable, Sequence, cast

import duckdb

from core.execution import ExecucaoConfig, MotorExecucao
from core.knowledge_engine.engine import KnowledgeEngine
from core.strategies.strategies import ESTRATEGIAS

_ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]
_MERCADOS_AVISTA = {"002", "012", "014", "034", "036", "038", "042", "078", "082", "096"}


class Candle:
    """Candle OHLC real do COTAHIST (precos em R$, 2 casas ja aplicadas na curadoria)."""

    __slots__ = (
        "data", "abertura", "maxima", "minima", "fechamento", "volume",
        "volume_financeiro", "numero_negocios", "lote", "codbdi", "especi",
        "isin", "tpmerc", "liquidez",
    )

    def __init__(
        self,
        data: date,
        abertura: float,
        maxima: float,
        minima: float,
        fechamento: float,
        volume: int,
        volume_financeiro: float,
        numero_negocios: int,
        lote: int,
        codbdi: str,
        especi: str,
        isin: str,
        tpmerc: str,
        liquidez: float,
    ) -> None:
        """Inicializa candle OHLC normalizado."""
        self.data = data
        self.abertura = abertura
        self.maxima = maxima
        self.minima = minima
        self.fechamento = fechamento
        self.volume = volume
        self.volume_financeiro = volume_financeiro
        self.numero_negocios = numero_negocios
        self.lote = lote
        self.codbdi = codbdi
        self.especi = especi
        self.isin = isin
        self.tpmerc = tpmerc
        self.liquidez = liquidez


def _f(v: object) -> float:
    try:
        if v is None:
            return 0.0
        return float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


def _i(v: object) -> int:
    try:
        if v is None:
            return 0
        return int(float(v))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0


def _para_data(ts: object) -> date | None:
    if isinstance(ts, datetime):
        return ts.date()
    if isinstance(ts, date):
        return ts
    try:
        return date.fromisoformat(str(ts)[:10])
    except ValueError:
        return None


def _candles_do_parquet(
    ativo: str, ano_ini: int, ano_fim: int, *, min_liquidez: float = 0.0
) -> list[Candle]:
    """Le candles OHLC completos reais do Parquet curado, filtra a vista/liquidez."""
    con = duckdb.connect()
    candles: list[Candle] = []
    for ano in range(ano_ini, ano_fim + 1):
        pq = f"data/curated/b3/cotahist/ano={ano}/*.parquet"
        try:
            df = con.execute(
                f"SELECT codbdi, especi, codisi, data_pregao, tmperc, preabe, premax, "
                f"premim, preult, quatot, voltot, totneg, faccot "
                f"FROM read_parquet('{pq}') WHERE codneg = ? ORDER BY data_pregao",
                [ativo],
            ).fetchdf()
        except Exception:
            continue
        for _, r in df.iterrows():
            codbdi = str(r["codbdi"] or "").strip().zfill(3)
            if codbdi not in _MERCADOS_AVISTA:
                continue
            d = _para_data(r["data_pregao"])
            if d is None:
                continue
            a = _f(r["preabe"])
            mx = _f(r["premax"])
            mn = _f(r["premim"])
            cl = _f(r["preult"])
            if min(a, mx, mn, cl) <= 0:
                continue
            vfin = _f(r["voltot"])
            candles.append(
                Candle(
                    data=d,
                    abertura=a,
                    maxima=mx,
                    minima=mn,
                    fechamento=cl,
                    volume=int(_i(r["quatot"])),
                    volume_financeiro=vfin,
                    numero_negocios=int(_i(r["totneg"])),
                    lote=int(_i(r["faccot"])) or 1,
                    codbdi=codbdi,
                    especi=str(r["especi"] or "").strip(),
                    isin=str(r["codisi"] or "").strip(),
                    tpmerc=str(r["tmperc"] or "").strip(),
                    liquidez=vfin,
                )
            )
    con.close()
    por_data: dict[date, Candle] = {}
    for c in candles:
        por_data[c.data] = c
    candles = [por_data[d] for d in sorted(por_data)]
    if min_liquidez > 0:
        candles = [c for c in candles if c.liquidez >= min_liquidez]
    return candles



def _espaco() -> dict[str, tuple[object, ...]]:
    return {
        "l": ("float", 0.0, 0.02),
        "s": ("float", -0.02, 0.0),
    }


def _serie_ohlc(candles: list[Candle]) -> list[tuple[date, float, float, float, float]]:
    """Retorna serie OHLC: (data, abertura, maxima, minima, fechamento)."""
    return [(c.data, c.abertura, c.maxima, c.minima, c.fechamento) for c in candles]


def _sharpe_serie(patrimonio: Sequence[float]) -> float:
    """Calcula Sharpe real a partir da serie de patrimonio (retorno diario)."""
    if len(patrimonio) < 2:
        return 0.0
    r: list[float] = []
    for i in range(1, len(patrimonio)):
        p_prev = patrimonio[i - 1]
        p_curr = patrimonio[i]
        if p_prev > 0 and p_curr > 0:
            r.append(p_curr / p_prev - 1.0)
    if len(r) < 2:
        return 0.0
    n = len(r)
    media = sum(r) / n
    var = sum((x - media) ** 2 for x in r) / n
    desvio = var**0.5
    if desvio <= 0:
        return 0.0
    return (media / desvio) * (252**0.5)  # type: ignore[no-any-return]


def _construir_sinal(
    funcao: Callable[..., int], params: dict[str, object], candles: list[Candle]
) -> Callable[[str, object, float], int]:
    datas = [c.data for c in candles]
    precos = [c.fechamento for c in candles]
    idx_por_ts: dict[date, int] = {d: i for i, d in enumerate(datas)}

    def sinal(_ticker: str, ts: object, _preco: float) -> int:
        d = _para_data(ts)
        if d is None:
            return 0
        i = idx_por_ts.get(d, -1)
        if i < 0:
            j = -1
            for k, dd in enumerate(datas):
                if dd <= d:
                    j = k
                else:
                    break
            i = j
        if i < 0:
            return 0
        return int(funcao(precos[: i + 1], i, **params))

    return sinal


def _avaliar_motor(
    candles: list[Candle],
    funcao: Callable[..., int],
    params: dict[str, object],
    cfg: ExecucaoConfig,
    historico_candles: list[Candle] | None = None,
) -> dict[str, float]:
    """Roda a estrategia no motor homologado e devolve metricas liquidas.

    Custos/slippage sao aplicados pelo MotorExecucao (retorno liquido do
    periodo). n_operacoes vem do ledger (res.ordens). Sem shorts.

    Se historico_candles for informado, o sinal usa o historico COMPLETO
    (historico + avaliacao) para preservar o aquecimento dos indicadores,
    mas o motor executa APENAS sobre as candles de avaliacao.
    """
    if not candles:
        return {
            "retorno_liq": 0.0,
            "n_operacoes": 0.0,
            "mdd": 0.0,
            "custos_total": 0.0,
            "reconciliado": 0.0,
            "sharpe": 0.0,
        }

    all_candles = (historico_candles or []) + candles
    sinal = _construir_sinal(funcao, params, all_candles)
    serie = _serie_ohlc(candles)
    motor = MotorExecucao(cfg)
    res = motor.executar({"ativo": serie}, sinal)
    lucro = res.caixa_final / cfg.capital_inicial - 1.0
    sharpe = _sharpe_serie(res.patrimonio_serie)
    return {
        "retorno_liq": lucro,
        "n_operacoes": float(len(res.ordens)),
        "mdd": res.max_drawdown / 100.0,
        "custos_total": res.custos_total,
        "reconciliado": 1.0 if res.reconciliado else 0.0,
        "sharpe": sharpe,
    }


def _sinal_limiares(precos: Sequence[float], i: int, lim_up: float, lim_dn: float) -> int:
    """Sinal por limiar sobre retorno do periodo anterior (causal, long-only).

    Usa retorno calculado de precos (nao serie de retornos precomputada),
    para execucao no motor homologado com candles OHLC reais.
    """
    if i <= 1:
        return 0
    prev = precos[i - 2]
    if prev <= 0:
        return 0
    ret_prev = (precos[i - 1] - prev) / prev
    if ret_prev > lim_up:
        return 1
    # sem shorts: limiar de baixa => fora (0), nao -1
    if ret_prev < lim_dn:
        return 0
    return 0


def _sinal_para(nome: str) -> Callable[..., int]:
    if nome == "momentum_limiares":
        def _fn(precos: Sequence[float], i: int, **p: object) -> int:
            return _sinal_limiares(
                precos,
                i,
                float(p.get("l", 0.0)),  # type: ignore[arg-type]
                float(p.get("s", 0.0)),  # type: ignore[arg-type]
            )

        return _fn
    fn = ESTRATEGIAS.get(nome)
    if fn is None:
        raise ValueError(f"estrategia desconhecida: {nome}")
    return fn


_ESPACOS_MOTOR: dict[str, dict[str, tuple[object, ...]]] = {
    "sma_cross": {"fast": ("int", 2, 60), "slow": ("int", 5, 200)},
    "ema_cross": {"fast": ("int", 2, 60), "slow": ("int", 5, 200)},
    "rsi": {
        "window": ("int", 5, 40),
        "sobrelustro": ("float", 60.0, 85.0),
        "subvendido": ("float", 15.0, 40.0),
    },
    "momentum": {"window": ("int", 5, 60)},
    "reversao_media": {"window": ("int", 5, 60), "z": ("float", 0.5, 2.5)},
    "breakout": {"window": ("int", 10, 60), "atr_mult": ("float", 0.5, 3.0)},
    "bollinger": {"window": ("int", 10, 40), "n_std": ("float", 1.0, 3.0)},
    "adx": {"window": ("int", 7, 30), "limiar": ("float", 15.0, 35.0)},
    "macd": {"fast": ("int", 5, 20), "slow": ("int", 15, 40), "sinal": ("int", 5, 15)},
    "momentum_limiares": {"l": ("float", 0.0, 0.02), "s": ("float", -0.02, 0.0)},
}

_PARAMS_PADRAO: dict[str, dict[str, object]] = {
    "sma_cross": {"fast": 10, "slow": 30},
    "ema_cross": {"fast": 12, "slow": 26},
    "rsi": {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0},
    "momentum": {"window": 20},
    "reversao_media": {"window": 20, "z": 1.0},
    "breakout": {"window": 20, "atr_mult": 2.0},
    "bollinger": {"window": 20, "n_std": 2.0},
    "adx": {"window": 14, "limiar": 25.0},
    "macd": {"fast": 12, "slow": 26, "sinal": 9},
    "momentum_limiares": {"l": 0.0, "s": 0.0},
    "combinada": {"modo": "sma+rsi"},
}


def _espaco_motor(nome: str) -> dict[str, tuple[object, ...]]:
    return dict(_ESPACOS_MOTOR.get(nome, _espaco()))


def _params_padrao(nome: str) -> dict[str, object]:
    return dict(_PARAMS_PADRAO.get(nome, {}))



def _hash_dataset(candles: list[Candle]) -> str:
    import hashlib

    h = hashlib.sha256()
    for c in candles:
        h.update(
            f"{c.data.isoformat()}|{c.abertura}|{c.maxima}|{c.minima}|{c.fechamento}|{c.volume}|{c.volume_financeiro}|{c.numero_negocios}|{c.tpmerc}|{c.codbdi}|{c.isin}\n".encode()
        )
    return h.hexdigest()


def _git_commit() -> str:
    import subprocess

    try:
        out = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL)
        return out.strip()
    except Exception:
        return "desconhecido"


def _registrar_tentativa(resultado: dict[str, Any]) -> None:
    """Registra cada tentativa em JSONL (auditavel)."""
    from pathlib import Path as _Path

    out_dir = _Path("data/reports/pesquisa_real")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "tentativas.jsonl"
    payload = dict(resultado)
    payload["registrado_em"] = datetime.now(UTC).isoformat()
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")


def _registrar_trial(
    ativo: str,
    estrategia: str,
    janela_idx: int,
    params: dict[str, Any],
    metrica: float,
    dataset_hash: str,
    commit: str,
    n_trials: int,
) -> None:
    """Registra cada trial individualmente em JSONL (auditavel, on_trial)."""
    from pathlib import Path as _Path

    out_dir = _Path("data/reports/pesquisa_real")
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "trials.jsonl"
    payload = {
        "tipo": "trial",
        "ativo": ativo,
        "estrategia": estrategia,
        "janela_idx": janela_idx,
        "parametros": params,
        "metrica": metrica,
        "dataset_hash": dataset_hash,
        "commit": commit,
        "n_trials": n_trials,
        "registrado_em": datetime.now(UTC).isoformat(),
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, ensure_ascii=False, default=str) + "\n")


def pesquisar_ativo(  # noqa: C901 - complex walk-forward driver by design
    ativo: str,
    ano_ini: int,
    ano_fim: int,
    ke: KnowledgeEngine,
    janela_treino: int,
    janela_teste: int,
    n_trials: int,
    estrategia: str = "momentum_limiares",
    min_liquidez: float = 0.0,
    capital: float = 1_000_000.0,
    rdb_url: str | None = None,
    semilla: int = 42,
) -> dict[str, Any]:
    """Executa pesquisa walk-forward com motor homologado e registra tentativa."""
    candles = _candles_do_parquet(ativo, ano_ini, ano_fim, min_liquidez=min_liquidez)
    if len(candles) < janela_treino + janela_teste + 60:
        return {"ativo": ativo, "erro": f"dados insuficientes ({len(candles)} candles)"}

    cfg = ExecucaoConfig(
        capital_inicial=capital,
        taxa_corretagem=0.0030,
        taxa_emolumentos=0.0030,
        slippage=0.0010,
        stop_pct=0.0,
        alvo_pct=0.0,
        desfase_execucao=1,
    )
    n = len(candles)
    corte = n - janela_teste
    if corte <= janela_treino + 30:
        return {"ativo": ativo, "erro": "janela intocado ausente/insuficiente"}

    fn = _sinal_para(estrategia)
    espaco_motor = _espaco_motor(estrategia)
    params_base = _params_padrao(estrategia)

    # Validacao de parametros vs tamanho da janela de treino.
    max_param_vs_treino: dict[str, str] = {
        "sma_cross": "slow",
        "ema_cross": "slow",
        "rsi": "window",
        "momentum": "window",
        "reversao_media": "window",
        "breakout": "window",
        "bollinger": "window",
        "adx": "window",
        "macd": "slow",
    }
    max_param_name = max_param_vs_treino.get(estrategia)
    if max_param_name and max_param_name in espaco_motor:
        max_val_raw = espaco_motor[max_param_name][2]
        max_val_int = cast(int, max_val_raw)
        if max_val_int > janela_treino:
            return {
                "ativo": ativo,
                "erro": f"parametro {max_param_name} max={max_val_int} > janela_treino={janela_treino}",
            }

    # Walk-forward por janelas no bloco de treino (teste intocado separado).
    from core.research.optimizacao import gerar_janelas, otimizar_com_optuna

    candles_pesquisa = candles[:corte]
    candles_intocado = candles[corte:]
    janelas = gerar_janelas(len(candles_pesquisa), janela_treino, janela_teste, janela_teste)
    metricas_teste: list[dict[str, float]] = []
    params_por_janela: list[dict[str, Any]] = []
    diffs: list[float] = []

    dataset_hash = _hash_dataset(candles)
    commit = _git_commit()
    motor_versao = "MotorExecucao.v1"
    cost_key = f"c{int(cfg.taxa_corretagem*1000)}_e{int(cfg.taxa_emolumentos*1000)}_s{int(cfg.slippage*1000)}"

    for janela_idx, j in enumerate(janelas):
        treino_slice = candles_pesquisa[j.treino]
        teste_slice = candles_pesquisa[j.teste]

        def _avaliar(p: dict[str, Any], _tr: list[Candle] = treino_slice) -> float:
            merged = dict(params_base)
            merged.update(p)
            try:
                out = _avaliar_motor(_tr, fn, merged, cfg)
            except Exception:
                return -1e9
            return float(out["retorno_liq"])

        if espaco_motor:
            train_start = treino_slice[0].data.isoformat() if treino_slice else "0"
            train_end = treino_slice[-1].data.isoformat() if treino_slice else "0"
            study_name = (
                f"luminor_{estrategia}_{ativo}_"
                f"tr{janela_treino}_te{janela_teste}_"
                f"{train_start}_{train_end}_"
                f"{dataset_hash[:16]}_"
                f"{motor_versao}_"
                f"{cost_key}"
            ) if rdb_url else None

            def _on_trial(p: dict[str, Any], v: float, _ji: int = janela_idx) -> None:
                _registrar_trial(
                    ativo=ativo,
                    estrategia=estrategia,
                    janela_idx=_ji,
                    params=p,
                    metrica=v,
                    dataset_hash=dataset_hash,
                    commit=commit,
                    n_trials=n_trials,
                )

            params_best_j, metrica_treino_j = otimizar_com_optuna(
                [c.fechamento for c in treino_slice],
                espaco_motor,
                _avaliar,
                n_trials=n_trials,
                semilla=semilla,
                storage=rdb_url,
                study_name=study_name,
                on_trial=_on_trial,
            )
        else:
            params_best_j, metrica_treino_j = {}, _avaliar({})
        merged_best = dict(params_base)
        merged_best.update(params_best_j)
        params_por_janela.append(merged_best)
        # Avaliacao no teste COM historico de aquecimento (treino completo)
        out_teste_j = _avaliar_motor(
            teste_slice, fn, merged_best, cfg, historico_candles=candles_pesquisa[:j.treino.stop]
        )
        # Rejeita estrategias sem operacoes no teste (zero-trade nao eh evidencia de eficiencia)
        if out_teste_j.get("n_operacoes", 0.0) <= 0:
            out_teste_j["retorno_liq"] = -1e6
            out_teste_j["sharpe"] = -1e6
        metricas_teste.append(out_teste_j)
        diffs.append(float(metrica_treino_j) - float(out_teste_j["retorno_liq"]))

    params_final = params_por_janela[-1] if params_por_janela else params_base
    out_intocado = _avaliar_motor(candles_intocado, fn, params_final, cfg)
    out_full = _avaliar_motor(candles, fn, params_final, cfg)

    # Agrega metricas por janela (retorno liquido como metrica primaria).
    retornos_j = [m.get("retorno_liq", 0.0) for m in metricas_teste]
    media_teste = sum(retornos_j) / len(retornos_j) if retornos_j else 0.0
    desvio_teste = (sum((x - media_teste) ** 2 for x in retornos_j) / len(retornos_j)) ** 0.5 if retornos_j else 0.0
    estabilidade = 1.0 - (desvio_teste / abs(media_teste)) if media_teste != 0 else 0.0
    overfitting = sum(diffs) / len(diffs) if diffs else 0.0

    reg = ke.registrar_estrategia(
        f"{estrategia}_{ativo}",
        f"Estrategia {estrategia} em {ativo} (motor homologado, walk-forward)",
        estrategia,
        ativo=ativo,
        setor=None,
    )
    sid = reg.strategy_id
    reg_v = ke.registrar_versao(
        sid,
        params_final,
        {"motor": motor_versao, "sem_shorts": True, "walk_forward": True},
        {
            "retorno_liq_teste_medio": media_teste,
            "retorno_liq_teste_intocado": out_intocado["retorno_liq"],
            "n_operacoes_teste_intocado": out_intocado["n_operacoes"],
            "custos_teste_intocado": out_intocado["custos_total"],
            "retorno_liq_total": out_full["retorno_liq"],
            "overfitting_estimado": overfitting,
            "estabilidade": estabilidade,
            "n_janelas": float(len(janelas)),
        },
        date.today(),
        "pesquisa_real_motor_homologado_walkforward",
        observacoes=(
            f"ativo={ativo} treino={len(candles_pesquisa)} teste_intocado={len(candles_intocado)} "
            f"janelas={len(janelas)} trials={n_trials} seed={semilla} dataset_hash={dataset_hash} commit={commit}"
        ),
    )

    resultado: dict[str, Any] = {
        "ativo": ativo,
        "estrategia": estrategia,
        "n_candles": n,
        "n_train": len(candles_pesquisa),
        "n_teste": len(candles_intocado),
        "janelas": len(janelas),
        "params": params_final,
        "metrica_teste_media": media_teste,
        "overfitting_estimado": overfitting,
        "estabilidade": estabilidade,
        "teste_intocado": out_intocado,
        "teste": out_intocado,
        "total": out_full,
        "strategy_id": sid,
        "versao": reg_v.versao,
        "rdb_url": bool(rdb_url),
        "alertas": [] if janelas else ["sem janelas validas"],
        "tentativa": {
            "parametros": params_final,
            "seed": semilla,
            "periodo": {"ano_ini": ano_ini, "ano_fim": ano_fim},
            "dataset_hash": dataset_hash,
            "commit": commit,
            "custos": {
                "corretagem": cfg.taxa_corretagem,
                "emolumentos": cfg.taxa_emolumentos,
                "slippage": cfg.slippage,
                "custos_teste_intocado": out_intocado["custos_total"],
            },
            "metricas": {
                "retorno_liq_teste_medio": media_teste,
                "retorno_liq_teste_intocado": out_intocado["retorno_liq"],
                "n_operacoes_teste_intocado": out_intocado["n_operacoes"],
                "retorno_liq_total": out_full["retorno_liq"],
                "overfitting_estimado": overfitting,
                "estabilidade": estabilidade,
            },
            "versao_motor": motor_versao,
            "resultado": "OK" if out_intocado.get("reconciliado", 0.0) == 1.0 else "ALERTA_RECONCILIACAO",
        },
    }
    _registrar_tentativa(resultado)
    return resultado


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ativos", default=",".join(_ATIVOS_DEFAULT))
    ap.add_argument("--estrategia", default="momentum_limiares", choices=list(ESTRATEGIAS) + ["momentum_limiares"])
    ap.add_argument("--ano-ini", type=int, default=2015)
    ap.add_argument("--ano-fim", type=int, default=2025)
    ap.add_argument("--janela-treino", type=int, default=252)
    ap.add_argument("--janela-teste", type=int, default=60)
    ap.add_argument("--trials", type=int, default=50)
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--min-liquidez", type=float, default=0.0)
    ap.add_argument("--rdb-url", default=os.environ.get("OPTUNA_RDB_URL"))
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    db_url = os.environ.get("LUMINOR_DB_URL", "sqlite:///data/knowledge.db")
    ke = KnowledgeEngine(db_url=db_url)
    resultados: list[dict[str, Any]] = []
    for ativo in ativos:
        try:
            r = pesquisar_ativo(
                ativo,
                args.ano_ini,
                args.ano_fim,
                ke,
                args.janela_treino,
                args.janela_teste,
                args.trials,
                estrategia=args.estrategia,
                min_liquidez=args.min_liquidez,
                capital=args.capital,
                rdb_url=args.rdb_url,
            )
        except Exception as exc:  # noqa: BLE001
            r = {"ativo": ativo, "erro": str(exc)}
        resultados.append(r)
        print(json.dumps(r, ensure_ascii=False, default=str))

    ok = [r for r in resultados if "erro" not in r]
    print("\n=== Resumo ===")
    print(f"ativos={len(resultados)} ok={len(ok)} erros={len(resultados)-len(ok)}")
    for r in ok:
        t = r.get("teste", {})
        print(
            f"  {r['ativo']}/{r.get('estrategia', 'momentum_limiares')}: "
            f"ret_liq_teste={float(t.get('retorno_liq', 0.0)):.4%} "
            f"ops={float(t.get('n_operacoes', 0.0)):.0f} "
            f"custos={float(t.get('custos_total', 0.0)):.2f} "
            f"rec={float(t.get('reconciliado', 0.0)):.0f}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
