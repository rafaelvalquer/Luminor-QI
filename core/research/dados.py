"""Dados reais B3 (COTAHIST) e avaliação padronizada via MotorExecucao (V5).

Fonte primaria: Parquet curado em ``data/curated/b3/cotahist/ano=*/`` (gerado a
partir dos ZIPs COTAHIST da B3). Fallback: CSVs extraidos em ``storage/``.

Candles sao reais (abertura/maxima/minima/fechamento, volume, numero de
negocios, codigo de mercado e especie). Nao ha dados ficticios nem simulacao
independente: a estrategia e executada pelo motor homologado
(``core.execution.MotorExecucao``) com custos, slippage e ledger.

Uso:
    from core.research.dados import carregar_candles, avaliar_estrategia
    candles = carregar_candles("ITUB4", 2015, 2025)
    metricas = avaliar_estrategia(candles, funcao, params, cfg)
"""
from __future__ import annotations

import csv
import glob
import math
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Callable, Sequence

from core.execution import ExecucaoConfig, MotorExecucao

_DIR_PARQUET = "data/curated/b3/cotahist"
_DIR_CSV = "storage"

# Codigos de mercado de avestivos (spot) usados pelo COTAHIST.
_MERCADOS_AVISTA = {
    "002",
    "012",
    "014",
    "034",
    "036",
    "038",
    "042",
    "078",
    "082",
    "096",
}


@dataclass
class Candle:
    """Candle OHLC real do COTAHIST (preco em R$)."""

    data: date
    abertura: float
    maxima: float
    minima: float
    fechamento: float
    volume: int = 0
    volume_financeiro: float = 0.0
    numero_negocios: int = 0
    lote: int = 1
    codbdi: str = ""
    especi: str = ""
    isin: str = ""
    tpmerc: str = ""
    liquidez: float = 0.0
    fator_cotacao: float = 1.0

    def ohlc(self) -> tuple[date, float, float, float, float]:
        """Retorna (data, abertura, maxima, minima, fechamento) para o motor."""
        return (
            self.data,
            self.abertura,
            self.maxima,
            self.minima,
            self.fechamento,
        )


def _f(v: object) -> float:
    try:
        return 0.0 if v is None else float(v)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0


def _i(v: object) -> int:
    try:
        return 0 if v is None else int(float(v))  # type: ignore[arg-type]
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
    """Le candles reais do Parquet curado (DuckDB), filtra vista/liquidez."""
    try:
        import duckdb
    except Exception:  # pragma: no cover
        return []
    caminho = f"{_DIR_PARQUET}/ano=*/*.parquet"
    if not glob.glob(caminho):
        return []
    con = duckdb.connect()
    try:
        df = con.execute(
            f"SELECT codbdi, especi, codisi, data_pregao, tmperc, preabe, premax, "
            f"premim, preult, quatot, voltot, totneg, faccot "
            f"FROM read_parquet('{caminho}') WHERE codneg = ? ORDER BY data_pregao",
            [ativo],
        ).fetchdf()
    except Exception:  # pragma: no cover
        return []
    finally:
        con.close()

    por_data: dict[date, Candle] = {}
    for _, r in df.iterrows():
        codbdi = str(r["codbdi"] or "").strip().zfill(3)
        if codbdi not in _MERCADOS_AVISTA:
            continue
        d = _para_data(r["data_pregao"])
        if d is None or d.year < ano_ini or d.year > ano_fim:
            continue
        a, mx, mn, cl = _f(r["preabe"]), _f(r["premax"]), _f(r["premim"]), _f(r["preult"])
        if min(a, mx, mn, cl) <= 0:
            continue
        vfin = _f(r["voltot"])
        faccot = _f(r["faccot"]) or 1.0
        c = Candle(
            data=d,
            abertura=a,
            maxima=mx,
            minima=mn,
            fechamento=cl,
            volume=_i(r["quatot"]),
            volume_financeiro=vfin,
            numero_negocios=_i(r["totneg"]),
            lote=1,
            codbdi=codbdi,
            especi=str(r["especi"] or "").strip(),
            isin=str(r["codisi"] or "").strip(),
            tpmerc=str(r["tmperc"] or "").strip(),
            liquidez=vfin,
            fator_cotacao=faccot,
        )
        por_data[d] = c
    candles = [por_data[d] for d in sorted(por_data)]
    if min_liquidez > 0:
        candles = [c for c in candles if c.liquidez >= min_liquidez]
    return candles


def _candles_do_csv(
    ativo: str, ano_ini: int, ano_fim: int, *, min_liquidez: float = 0.0
) -> list[Candle]:
    """Le candles reais dos CSVs COTAHIST extraidos (fallback)."""
    por_data: dict[date, Candle] = {}
    for p in sorted(glob.glob(f"{_DIR_CSV}/*COTAHIST*.csv")):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                leitor = csv.DictReader(f)
                for row in leitor:
                    cod = (row.get("codneg") or "").strip().upper()
                    if cod != ativo.upper():
                        continue
                    d = _para_data(row.get("data_pregao"))
                    if d is None or d.year < ano_ini or d.year > ano_fim:
                        continue
                    a = _f(row.get("preabe"))
                    mx = _f(row.get("premax"))
                    mn = _f(row.get("premim"))
                    cl = _f(row.get("preult"))
                    if min(a, mx, mn, cl) <= 0:
                        continue
                    # volume financeiro = valor total negociado (voltot), NUNCA
                    # preço de oferta (preofv). Ver V6.2 ETAPA 1 item 4.
                    vfin = _f(row.get("voltot"))
                    faccot = _f(row.get("faccot")) or 1.0
                    c = Candle(
                        data=d,
                        abertura=a,
                        maxima=mx,
                        minima=mn,
                        fechamento=cl,
                        volume=_i(row.get("quatot")),
                        volume_financeiro=vfin,
                        numero_negocios=_i(row.get("totneg")),
                        lote=1,
                        codbdi=(row.get("codbdi") or "").strip().zfill(3),
                        especi=(row.get("especi") or "").strip(),
                        isin=(row.get("codisi") or "").strip(),
                        tpmerc=(row.get("tmperc") or "").strip(),
                        liquidez=vfin,
                        fator_cotacao=faccot,
                    )
                    por_data[d] = c
        except Exception:  # pragma: no cover
            continue
    candles = [por_data[d] for d in sorted(por_data)]
    if min_liquidez > 0:
        candles = [c for c in candles if c.liquidez >= min_liquidez]
    return candles


def carregar_candles(
    ativo: str,
    ano_ini: int = 2000,
    ano_fim: int = 2026,
    *,
    min_liquidez: float = 0.0,
) -> list[Candle]:
    """Carrega candles reais do ativo (parquet preferencial, CSV fallback)."""
    candles = _candles_do_parquet(ativo, ano_ini, ano_fim, min_liquidez=min_liquidez)
    if not candles:
        candles = _candles_do_csv(ativo, ano_ini, ano_fim, min_liquidez=min_liquidez)
    return candles


def serie_ohlc(candles: Sequence[Candle]) -> list[tuple[date, float, float, float, float]]:
    """Retorna a serie OHLC para o MotorExecucao."""
    return [c.ohlc() for c in candles]


def _construir_sinal(
    funcao: Callable[..., int], params: dict[str, Any], candles: Sequence[Candle]
) -> Callable[[str, object, float], int]:
    """Adapta uma funcao causal `sinal(precos, i, **params)` ao MotorExecucao."""
    datas = [c.data for c in candles]
    precos = [c.fechamento for c in candles]
    highs = [c.maxima for c in candles] if hasattr(candles[0], "maxima") else precos
    lows = [c.minima for c in candles] if hasattr(candles[0], "minima") else precos
    idx_por_ts: dict[date, int] = {d: i for i, d in enumerate(datas)}
    datas_list = list(datas)

    def sinal(_ticker: str, ts: object, _preco: float) -> int:
        d = _para_data(ts)
        if d is None:
            return 0
        i = idx_por_ts.get(d, -1)
        if i < 0:
            i = -1
            for k, dd in enumerate(datas_list):
                if dd <= d:
                    i = k
                else:
                    break
        if i < 0:
            return 0
        kwargs = {}
        # passar OHLC se a funcao aceitar
        import inspect
        sig = inspect.signature(funcao)
        if "high" in sig.parameters:
            kwargs["high"] = highs[: i + 1]
        if "low" in sig.parameters:
            kwargs["low"] = lows[: i + 1]
        return int(funcao(precos[: i + 1], i, **params, **kwargs))

    return sinal


def _media(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def _sharpe_serie(patrimonio: Sequence[float]) -> float:
    if len(patrimonio) < 2:
        return 0.0
    r: list[float] = []
    for i in range(1, len(patrimonio)):
        p_prev, p_curr = patrimonio[i - 1], patrimonio[i]
        if p_prev > 0 and p_curr > 0:
            r.append(p_curr / p_prev - 1.0)
    if len(r) < 2:
        return 0.0
    media = sum(r) / len(r)
    var = sum((x - media) ** 2 for x in r) / len(r)
    desvio = var**0.5
    if desvio <= 0:
        return 0.0
    return (media / desvio) * (252**0.5)


def _sortino_serie(patrimonio: Sequence[float]) -> float:
    if len(patrimonio) < 2:
        return 0.0
    r: list[float] = []
    for i in range(1, len(patrimonio)):
        p_prev, p_curr = patrimonio[i - 1], patrimonio[i]
        if p_prev > 0 and p_curr > 0:
            r.append(p_curr / p_prev - 1.0)
    if len(r) < 2:
        return 0.0
    media = sum(r) / len(r)
    neg = [x for x in r if x < 0]
    downside = math.sqrt(sum(x * x for x in neg) / len(neg)) if neg else 0.0
    if downside <= 0:
        return 0.0
    return (media / downside) * (252**0.5)


def _metricas_motor(res: Any, cfg: ExecucaoConfig) -> dict[str, float]:
    """Metricas completas a partir do ResultadoExecucao (líquidas)."""
    patrimonio = list(res.patrimonio_serie)
    lucro = res.caixa_final / cfg.capital_inicial - 1.0
    # PnL realizado do ledger (trades fechados) vs caixa final.
    pnl_ledger = sum(t.pnl_realizado or 0.0 for t in res.trade_ledger)
    gains = [t.pnl_realizado for t in res.trade_ledger if (t.pnl_realizado or 0) > 0]
    losses = [abs(t.pnl_realizado) for t in res.trade_ledger if (t.pnl_realizado or 0) < 0]
    pf = sum(gains) / sum(losses) if losses else (1e9 if gains else 0.0)
    n_trades = len(res.trade_ledger)
    # Retornos diarios para estabilidade e consistencia.
    rets: list[float] = []
    for i in range(1, len(patrimonio)):
        p_prev, p_curr = patrimonio[i - 1], patrimonio[i]
        if p_prev > 0 and p_curr > 0:
            rets.append(p_curr / p_prev - 1.0)
    if rets:
        media_r = sum(rets) / len(rets)
        var_r = sum((x - media_r) ** 2 for x in rets) / len(rets)
        desvio_r = var_r**0.5
        # Estabilidade: 1 - desvio/|media| (limitada), e taxa de dias positivos.
        estab = 1.0 - (desvio_r / abs(media_r)) if media_r != 0 else 0.0
        positivos = sum(1 for x in rets if x > 0) / len(rets)
        lucro_medio = media_r
        perda_media = (
            -sum(x for x in rets if x < 0) / len(rets) if any(x < 0 for x in rets) else 0.0
        )
        expectancia = lucro_medio - perda_media
    else:
        estab = 0.0
        positivos = 0.0
        expectancia = 0.0
    return {
        "retorno_liq": lucro,
        "patrimonio_final": res.patrimonio_final,
        "sharpe": _sharpe_serie(patrimonio),
        "sortino": _sortino_serie(patrimonio),
        "mdd": res.max_drawdown / 100.0,
        "custos_total": res.custos_total,
        "custos_pct": res.custos_total / max(cfg.capital_inicial, 1e-9),
        "n_operacoes": float(len(res.ordens)),
        "n_trades": float(n_trades),
        "pnl_ledger": pnl_ledger,
        "profit_factor": pf if math.isfinite(pf) else 1e9,
        "reconciliado": 1.0 if res.reconciliado else 0.0,
        "rejeitadas": float(len(res.rejeitadas)),
        "alertas": float(len(res.alertas)),
        "estabilidade": estab,
        "dias_positivos": positivos,
        "expectancia": expectancia,
        "retornos_diarios": rets,
        "capital_inicial": cfg.capital_inicial,
        "exposicao_media": _media(res.exposicao_serie),
        "turnover": float(res.turnover),
        "retorno_ajustado_exposicao": (lucro / _media(res.exposicao_serie)
                                       if _media(res.exposicao_serie) > 0 else 0.0),
    }


def avaliar_estrategia(
    candles: Sequence[Candle],
    funcao: Callable[..., int],
    params: dict[str, Any],
    cfg: ExecucaoConfig,
    *,
    historico_candles: Sequence[Candle] | None = None,
    strategy_id: str | None = None,
    version_id: str | None = None,
) -> dict[str, float]:
    """Executa a estrategia no motor homologado e devolve metricas liquidas.

    O sinal usa o historico completo (aquecimento de indicadores) mas o motor
    executa apenas em `candles` (janela de avaliacao). Custos/slippage sao
    aplicados pelo MotorExecucao; n_operacoes vem do ledger; reconciliation
    checada.
    """
    if not candles:
        return {
            "retorno_liq": 0.0,
            "patrimonio_final": cfg.capital_inicial,
            "sharpe": 0.0,
            "sortino": 0.0,
            "mdd": 0.0,
            "custos_total": 0.0,
            "custos_pct": 0.0,
            "n_operacoes": 0.0,
            "n_trades": 0.0,
            "pnl_ledger": 0.0,
            "profit_factor": 0.0,
            "reconciliado": 0.0,
            "rejeitadas": 0.0,
            "alertas": 0.0,
            "retornos_diarios": [],
            "capital_inicial": cfg.capital_inicial,
        }
    all_candles = (historico_candles or []) + list(candles)
    sinal = _construir_sinal(funcao, params, all_candles)
    serie = serie_ohlc(candles)
    motor = MotorExecucao(cfg)
    res = motor.executar(
        {"ativo": serie},
        sinal,
        strategy_id=strategy_id,
        version_id=version_id,
    )
    return _metricas_motor(res, cfg)


def carregar_candles_ajustadas(
    ativo: str,
    ano_ini: int = 2000,
    ano_fim: int = 2026,
    *,
    min_liquidez: float = 0.0,
) -> tuple[list[Candle], list[Candle], list, list[dict]]:
    """Carrega brutos + ajustados por eventos corporativos detectados.

    Retorna (ajustados, brutos, eventos, manifesto). O ajuste é retrospectivo
    de desdobramentos/grupamentos/bonificações detectados por razão preço/
    volume financeiro (ver core.research.ajustes). Proventos não estão no
    COTAHIST CSV: a série de retorno é de preço (sem proventos), documentado.
    """
    from core.research.ajustes import ajustar_serie, detectar_eventos

    brutos = carregar_candles(ativo, ano_ini, ano_fim, min_liquidez=min_liquidez)
    eventos = detectar_eventos(brutos)
    ajustados, manifesto = ajustar_serie(brutos, eventos)
    return ajustados, brutos, eventos, manifesto


def avaliar_sinal_motor(
    candles: Sequence[Candle],
    sinal_ts: Callable[[Sequence[Candle], int], int],
    cfg: ExecucaoConfig,
    *,
    historico_candles: Sequence[Candle] | None = None,
    strategy_id: str | None = None,
    version_id: str | None = None,
) -> dict[str, float]:
    """Executa um sinal (candles, i) -> int no motor, com defasagem e aquecimento.

    O sinal é avaliado no barra de sinal (i - desfase), usando dados até o
    fechamento dessa barra; a execução ocorre na abertura da barra seguinte.
    Isto permite usar volume/OHLC completos sem look-ahead.
    """
    allc = (historico_candles or []) + list(candles)
    idx = {c.data: k for k, c in enumerate(allc)}
    desfase = max(1, cfg.desfase_execucao)

    def sinal(_ticker: str, ts: object, _preco: float) -> int:
        d = _para_data(ts)
        if d is None or d not in idx:
            return 0
        i_exec = idx[d]
        i_sinal = i_exec - desfase
        if i_sinal < 0:
            return 0
        return int(sinal_ts(allc, i_sinal))

    res = MotorExecucao(cfg).executar(
        {"ativo": serie_ohlc(candles)}, sinal,
        strategy_id=strategy_id, version_id=version_id,
    )
    return _metricas_motor(res, cfg)


def buy_and_hold(
    candles: Sequence[Candle],
    cfg: ExecucaoConfig | None = None,
    *,
    historico_candles: Sequence[Candle] | None = None,
) -> dict[str, float]:
    """Buy & Hold verdadeiro via MotorExecucao: 100% de alocação, sem stop/alvo.

    Compra no pregão de execução seguinte ao primeiro candle, mantém posição
    e liquida no último fechamento. Não usa diferença preço final/inicial.
    """
    if cfg is None:
        cfg = ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                             taxa_emolumentos=0.003, slippage=0.001,
                             fator_alocacao=1.0, stop_pct=0.0, alvo_pct=0.0)
    else:
        cfg = ExecucaoConfig(
            capital_inicial=cfg.capital_inicial,
            taxa_corretagem=cfg.taxa_corretagem,
            taxa_emolumentos=cfg.taxa_emolumentos,
            slippage=cfg.slippage,
            fator_alocacao=1.0,
            stop_pct=0.0,
            alvo_pct=0.0,
            limite_liquidez=cfg.limite_liquidez,
            desfase_execucao=cfg.desfase_execucao,
        )
    return avaliar_estrategia(
        candles, lambda _t, _i, **_k: 1, {}, cfg,
        historico_candles=historico_candles,
        strategy_id="buy_and_hold", version_id="1",
    )


def hash_dataset(candles: Sequence[Candle]) -> str:
    """Hash determinístico do dataset (auditoria/point-in-time)."""
    import hashlib

    h = hashlib.sha256()
    for c in candles:
        h.update(
            f"{c.data.isoformat()}|{c.abertura}|{c.maxima}|{c.minima}|"
            f"{c.fechamento}|{c.volume}|{c.volume_financeiro}|"
            f"{c.numero_negocios}|{c.tpmerc}|{c.codbdi}|{c.isin}|{c.fator_cotacao}\n".encode()
        )
    return h.hexdigest()


__all__ = [
    "Candle",
    "carregar_candles",
    "carregar_candles_ajustadas",
    "serie_ohlc",
    "avaliar_estrategia",
    "avaliar_sinal_motor",
    "buy_and_hold",
    "hash_dataset",
]
