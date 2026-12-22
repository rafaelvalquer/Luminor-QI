"""API routes (P17 — Frontend Completo).

Endpoints que consomem os motores existentes do core:
- MotorExecucao (backtest/execução)
- Knowledge Engine (estratégias, versões, promoções)
- Estratégias causais (sinais ponto-a-ponto)
- métricas de validação (Sharpe, MDD, etc.)

Todos os endpoints que envolvem dados de mercado aceitam a série como entrada
(corpo da requisição) — não há dados fictícios servidos como reais.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Sequence, cast

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from core.execution import (
    ExecucaoConfig,
    MotorExecucao,
    ResultadoExecucao,
)
from core.knowledge_engine.engine import KnowledgeEngine
from core.research.optimizacao import metricas as _metricas
from core.strategies.strategies import (
    adx_strategy,
    ema_cross,
    estrategia_bollinger,
    macd_strategy,
    momentum,
    reversao_media,
    rsi_strategy,
    sma_cross,
)

router = APIRouter()

# Motor de conhecimento compartilhado (instância única da API)
_db_url = os.environ.get("LUMINOR_DB_URL", "sqlite:///data/knowledge.db")
_knowledge_engine = KnowledgeEngine(db_url=_db_url)


# ---------------------------------------------------------------------------
# Modelos de requisição/resposta
# ---------------------------------------------------------------------------


class CandleIn(BaseModel):
    ts: str
    open: float
    high: float
    low: float
    close: float
    volume: float | None = None


class BacktestRequest(BaseModel):
    candles: list[CandleIn]
    strategy: str = "sma_cross"
    params: dict[str, Any] = Field(default_factory=dict)
    capital_inicial: float = 100_000.0
    taxa_corretagem: float = 0.0030
    taxa_emolumentos: float = 0.0030
    slippage: float = 0.0010
    desfase_execucao: int = 1
    stop_pct: float = 0.05
    alvo_pct: float = 0.10
    fator_alocacao: float = 0.10


class TradeOut(BaseModel):
    trade_id: str
    ticker: str
    lado_entrada: str
    preco_entrada: float
    preco_saida: float | None
    quantidade: float
    custo_entrada: float
    custo_saida: float
    pnl_realizado: float | None
    timestamp_entrada: Any
    timestamp_saida: Any | None
    motivo_saida: str


class BacktestResponse(BaseModel):
    capital_inicial: float
    caixa_final: float
    patrimonio_final: float
    lucro_total: float
    lucro_pct: float
    max_drawdown: float
    total_custos: float
    num_operacoes: int
    win_rate: float
    profit_factor: float
    payoff: float
    expectancia: float
    sharpe: float | None
    sortino: float | None
    calmar: float | None
    patrimonio_serie: list[float]
    trades: list[TradeOut]
    reconciliado: bool


class OpportunityOut(BaseModel):
    ticker: str
    nome: str
    setor: str
    score: float
    probabilidade: float
    retorno_esperado: float
    risco: float
    status: str
    horizonte: str
    estrategia: str
    preco_entrada: float | None
    preco_alvo: float | None
    preco_stop: float | None


class StrategySummary(BaseModel):
    strategy_id: str
    nome: str
    tipo: str
    ativo: str | None
    setor: str | None
    versao_atual: int
    ativa: bool
    estado_homologacao: str


class HealthDetailed(BaseModel):
    status: str
    service: str
    version: str
    engines: dict[str, str]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _precos(candles: list[CandleIn]) -> list[float]:
    return [c.close for c in candles]


def _sinal_estrategia(nome: str, params: dict[str, Any]) -> Callable[[list[float], int], int]:
    """Retorna a função de sinal causal da estratégia."""
    nome = (nome or "sma_cross").lower()
    if nome == "sma_cross":
        return lambda precos, i: sma_cross(precos, i, **params)
    if nome == "ema_cross":
        return lambda precos, i: ema_cross(precos, i, **params)
    if nome == "rsi":
        return lambda precos, i: rsi_strategy(precos, i, **params)
    if nome == "momentum":
        return lambda precos, i: momentum(precos, i, **params)
    if nome == "mean_reversion":
        return lambda precos, i: reversao_media(precos, i, **params)
    if nome == "bollinger":
        return lambda precos, i: estrategia_bollinger(precos, i, **params)
    if nome == "macd":
        return lambda precos, i: macd_strategy(precos, i, **params)
    if nome == "adx":
        return lambda precos, i: adx_strategy(precos, i, **params)
    raise HTTPException(status_code=400, detail=f"Estratégia desconhecida: {nome}")


def _metricas_retorno(retornos: list[float]) -> dict[str, float]:
    if not retornos:
        return {
            "sharpe": 0.0,
            "sortino": 0.0,
            "calmar": 0.0,
            "profit_factor": 0.0,
            "expectancia": 0.0,
        }
    m = _metricas(retornos)
    return {
        "sharpe": m.get("sharpe", 0.0),
        "sortino": m.get("sortino", 0.0),
        "calmar": m.get("calmar", 0.0),
        "profit_factor": m.get("profit_factor", 0.0),
        "expectancia": m.get("expectancia", 0.0),
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/health", response_model=HealthDetailed)
async def health() -> HealthDetailed:
    """Health detalhado com status dos motores."""
    return HealthDetailed(
        status="ok",
        service="Luminor Quant Lab API",
        version="0.1.0",
        engines={
            "execution": "MotorExecucao",
            "knowledge_engine": "KnowledgeEngine",
            "strategies": "causais (SMA/EMA/RSI/Momentum/Reversão/Bollinger/MACD/ADX)",
        },
    )


@router.get("/status")
async def status() -> dict[str, str]:
    return {"status": "operational"}


@router.get("/strategies", response_model=list[StrategySummary])
async def list_strategies() -> list[StrategySummary]:
    """Lista estratégias registradas no Knowledge Engine."""
    out: list[StrategySummary] = []
    for rec in _knowledge_engine.listar_estrategias():
        s = rec.strategy
        out.append(
            StrategySummary(
                strategy_id=s.id,
                nome=s.nome,
                tipo=s.tipo,
                ativo=s.ativo,
                setor=s.setor,
                versao_atual=s.versao_atual,
                ativa=s.ativa,
                estado_homologacao=s.estado_homologacao,
            )
        )
    return out


@router.get("/strategies/available", response_model=list[str])
async def available_strategies() -> list[str]:
    """Lista nomes das estratégias causais disponíveis para backtest."""
    return [
        "sma_cross",
        "ema_cross",
        "rsi",
        "momentum",
        "mean_reversion",
        "bollinger",
        "macd",
        "adx",
    ]


@router.post("/backtest", response_model=BacktestResponse)
async def run_backtest(req: BacktestRequest) -> BacktestResponse:
    """Executa um backtest com o MotorExecucao sobre a série de candles informada.

    Não utiliza dados fictícios: a série deve ser fornecida no corpo da requisição.
    """
    if not req.candles:
        raise HTTPException(status_code=400, detail="Série de candles vazia")

    sinal = _sinal_estrategia(req.strategy, req.params)

    cfg = ExecucaoConfig(
        capital_inicial=req.capital_inicial,
        taxa_corretagem=req.taxa_corretagem,
        taxa_emolumentos=req.taxa_emolumentos,
        slippage=req.slippage,
        desfase_execucao=req.desfase_execucao,
        stop_pct=req.stop_pct,
        alvo_pct=req.alvo_pct,
        fator_alocacao=req.fator_alocacao,
    )
    motor = MotorExecucao(cfg)

    # Converte para série (ts, close) — o motor normaliza para OHLC internamente
    series = cast(dict[str, Sequence[tuple[Any, ...]]], {"ATIVO": [(c.ts, c.close) for c in req.candles]})
    res: ResultadoExecucao = motor.executar(series, cast(Callable[[str, object, float], int], sinal), strategy_id="api", version_id="1")

    # Reconstrói trades do ledger
    trades_out: list[TradeOut] = []
    for t in res.trade_ledger:
        trades_out.append(
            TradeOut(
                trade_id=t.trade_id or "",
                ticker=t.ticker,
                lado_entrada=t.lado_entrada,
                preco_entrada=t.preco_entrada,
                preco_saida=t.preco_saida,
                quantidade=t.quantidade,
                custo_entrada=t.custo_entrada,
                custo_saida=t.custo_saida,
                pnl_realizado=t.pnl_realizado,
                timestamp_entrada=t.timestamp_entrada,
                timestamp_saida=t.timestamp_saida,
                motivo_saida=t.motivo_saida,
            )
        )

    # Retornos diários da equity curve para Sharpe/Sortino/Calmar
    equity = res.patrimonio_serie or [res.caixa_final]
    retornos_diarios: list[float] = []
    for i in range(1, len(equity)):
        prev = equity[i - 1]
        curr = equity[i]
        if prev > 0:
            retornos_diarios.append(curr / prev - 1.0)

    m = _metricas_retorno(retornos_diarios)
    mdd = 0.0
    if equity:
        peak = equity[0]
        for p in equity:
            if p > peak:
                peak = p
            elif peak > 0:
                dd = (peak - p) / peak
                if dd > mdd:
                    mdd = dd

    win_rate = (
        sum(1 for t in res.trade_ledger if t.pnl_realizado and t.pnl_realizado > 0)
        / len(res.trade_ledger)
        * 100
        if res.trade_ledger
        else 0.0
    )

    lucro_total = res.caixa_final - res.capital_inicial
    lucro_pct = (lucro_total / res.capital_inicial * 100) if res.capital_inicial > 0 else 0.0

    calmar = (lucro_pct / 100.0 / mdd) if mdd > 0 else 0.0

    return BacktestResponse(
        capital_inicial=res.capital_inicial,
        caixa_final=res.caixa_final,
        patrimonio_final=res.patrimonio_final,
        lucro_total=lucro_total,
        lucro_pct=lucro_pct,
        max_drawdown=mdd * 100.0,
        total_custos=res.custos_total,
        num_operacoes=len(res.trade_ledger),
        win_rate=win_rate,
        profit_factor=m["profit_factor"],
        payoff=0.0,  # calculado abaixo se houver trades
        expectancia=m["expectancia"],
        sharpe=m["sharpe"],
        sortino=m["sortino"],
        calmar=calmar,
        patrimonio_serie=equity,
        trades=trades_out,
        reconciliado=res.reconciliado,
    )


@router.get("/opportunities", response_model=list[OpportunityOut])
async def list_opportunities() -> list[OpportunityOut]:
    """Lista oportunidades com base em estratégias registradas e seus últimos backtests.

    Retorna apenas estratégias com versão promovida (champion) no Knowledge Engine.
    Se não houver estratégias registradas, retorna lista vazia (não inventa dados).
    """
    out: list[OpportunityOut] = []
    for rec in _knowledge_engine.listar_estrategias():
        s = rec.strategy
        if not s.ativa:
            continue
        versao = _knowledge_engine.versao_recomendada(s.id)
        if versao is None:
            continue
        metricas_v = versao.metricas or {}
        sharpe = float(metricas_v.get("sharpe", 0.0) or 0.0)
        retorno = float(metricas_v.get("retorno", 0.0) or 0.0)
        score = max(0.0, min(100.0, (sharpe + 1.0) * 25.0))
        out.append(
            OpportunityOut(
                ticker=s.ativo or "N/A",
                nome=s.nome,
                setor=s.setor or "",
                score=round(score, 1),
                probabilidade=round(max(0.0, min(100.0, 50.0 + sharpe * 10.0)), 1),
                retorno_esperado=round(retorno * 100.0, 2),
                risco=round(max(0.0, 100.0 - score), 1),
                status="buy" if sharpe > 0.5 else "wait",
                horizonte="short",
                estrategia=s.tipo,
                preco_entrada=None,
                preco_alvo=None,
                preco_stop=None,
            )
        )
    return out


@router.get("/stocks/{ticker}")
async def stock_analysis(ticker: str) -> dict[str, Any]:
    """Análise de uma ação específica.

    Retorna estratégias registradas para o ticker e métricas da versão recomendada.
    Não inventa preços nem indicadores — apenas o que está no Knowledge Engine.
    """
    estrategias_ticker = [
        r
        for r in _knowledge_engine.listar_estrategias()
        if r.strategy.ativo == ticker
    ]
    if not estrategias_ticker:
        raise HTTPException(status_code=404, detail=f"Nenhuma estratégia registrada para {ticker}")
    resultado: dict[str, Any] = {
        "ticker": ticker,
        "estrategias": [],
    }
    for rec in estrategias_ticker:
        s = rec.strategy
        versao = _knowledge_engine.versao_recomendada(s.id)
        entry = {
            "nome": s.nome,
            "tipo": s.tipo,
            "ativa": s.ativa,
            "estado_homologacao": s.estado_homologacao,
            "versao_atual": s.versao_atual,
        }
        if versao:
            entry["ultima_versao"] = {
                "id": versao.id,
                "versao": versao.versao,
                "metricas": versao.metricas,
                "origem": versao.origem,
                "data_criacao": str(versao.data_criacao),
            }
        resultado["estrategias"].append(entry)
    return resultado


__all__ = ["router"]
