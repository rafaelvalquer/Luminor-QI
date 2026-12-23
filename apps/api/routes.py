"""API routes (P17 — Frontend Completo) com Segurança e Governança (P18).

Endpoints que consomem os motores existentes do core:
- MotorExecucao (backtest/execução)
- Knowledge Engine (estratégias, versões, promoções)
- Estratégias causais (sinais ponto-a-ponto)
- métricas de validação (Sharpe, MDD, etc.)

Todos os endpoints que envolvem dados de mercado aceitam a série como entrada
(corpo da requisição) — não há dados fictícios servidos como reais.

Endpoints públicos: GET /health, GET /status, POST /auth/login.
Demais endpoints exigem autenticação JWT (Bearer) com controle de acesso
baseado em papel (RBAC): VIEWER (leitura), ANALYST (execução), ADMIN (gestão).
"""

from __future__ import annotations

import os
from typing import Any, Callable, Sequence, cast

from fastapi import APIRouter, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel, EmailStr, Field

from core.execution import (
    ExecucaoConfig,
    MotorExecucao,
    ResultadoExecucao,
)
from core.knowledge_engine.engine import KnowledgeEngine
from core.research.optimizacao import metricas as _metricas
from core.security.audit import get_audit_logger
from core.security.auth import (
    authenticate_user,
    create_token_for_user,
    get_password_hash,
    get_user_store,
)
from core.security.dependencies import (
    AdminUser,
    AnalystUser,
    CurrentUser,
    ViewerUser,
)
from core.security.models import User, UserRole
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

# Logger de auditoria
_audit = get_audit_logger()

# OAuth2 (senha) para fluxo de login via bearer
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


# ---------------------------------------------------------------------------
# Modelos de requisição/resposta — Auth
# ---------------------------------------------------------------------------


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


class UserOut(BaseModel):
    id: str
    username: str
    email: str
    role: str
    is_active: bool
    created_at: str
    updated_at: str


class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str = Field(min_length=6)
    role: UserRole = UserRole.VIEWER


# ---------------------------------------------------------------------------
# Modelos de requisição/resposta — existentes (preservados)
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


def _audit_log(
    action: str,
    resource: str,
    user: User | None = None,
    details: dict[str, Any] | None = None,
    outcome: str = "success",
) -> None:
    _audit.log(
        action=action,
        resource=resource,
        user_id=user.id if user else None,
        username=user.username if user else None,
        details=details or {},
        outcome=outcome,
    )


# ---------------------------------------------------------------------------
# Endpoints de autenticação (públicos ou autenticados)
# ---------------------------------------------------------------------------


@router.post("/auth/login", response_model=TokenResponse)
async def login(req: LoginRequest) -> TokenResponse:
    """Autentica usuário e retorna token JWT de acesso."""
    user = authenticate_user(req.username, req.password)
    if user is None:
        _audit_log("login_falhou", "auth", details={"username": req.username}, outcome="failure")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos",
        )
    token = create_token_for_user(user)
    _audit_log("login", "auth", user=user, outcome="success")
    return TokenResponse(
        access_token=token.access_token,
        token_type=token.token_type,
        user=user.to_dict(),
    )


@router.post("/auth/register", response_model=UserOut)
async def register(
    req: UserCreate,
    current_user: AdminUser,
) -> UserOut:
    """Registra um novo usuário (apenas ADMIN)."""
    store = get_user_store()
    if store.get_by_username(req.username):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Usuário já existe")
    user = User(
        id="",  # preenchido pelo store
        username=req.username,
        email=req.email,
        hashed_password=get_password_hash(req.password),
        role=req.role,
        is_active=True,
    )
    # UserStore.add usa _novo_id interno; precisamos definir o id antes de adicionar.
    store.add(user)
    _audit_log(
        "registro_usuario",
        "users",
        user=current_user,
        details={"novo_usuario": user.username, "role": user.role.value},
        outcome="success",
    )
    return UserOut(**user.to_dict())


@router.get("/auth/me", response_model=UserOut)
async def me(current_user: CurrentUser) -> UserOut:
    """Retorna os dados do usuário autenticado."""
    return UserOut(**current_user.to_dict())


@router.get("/auth/users", response_model=list[UserOut])
async def list_users(current_user: AdminUser) -> list[UserOut]:
    """Lista todos os usuários (apenas ADMIN)."""
    store = get_user_store()
    return [UserOut(**u.to_dict()) for u in store.list_all()]


# ---------------------------------------------------------------------------
# Endpoints existentes (protegidos por RBAC)
# ---------------------------------------------------------------------------


@router.get("/health", response_model=HealthDetailed)
async def health() -> HealthDetailed:
    """Health detalhado com status dos motores (público)."""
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
async def api_status() -> dict[str, str]:
    return {"status": "operational"}


@router.get("/strategies", response_model=list[StrategySummary])
async def list_strategies(
    current_user: ViewerUser,
) -> list[StrategySummary]:
    """Lista estratégias registradas no Knowledge Engine (VIEWER+)."""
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
    _audit_log("listar_estrategias", "knowledge_engine", user=current_user)
    return out


@router.get("/strategies/available", response_model=list[str])
async def available_strategies(
    current_user: ViewerUser,
) -> list[str]:
    """Lista nomes das estratégias causais disponíveis para backtest (VIEWER+)."""
    _audit_log("listar_estrategias_disponiveis", "strategies", user=current_user)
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
async def run_backtest(
    req: BacktestRequest,
    current_user: AnalystUser,
) -> BacktestResponse:
    """Executa um backtest com o MotorExecucao sobre a série de candles informada (ANALYST+).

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

    series = cast(
        dict[str, Sequence[tuple[Any, ...]]], {"ATIVO": [(c.ts, c.close) for c in req.candles]}
    )
    res: ResultadoExecucao = motor.executar(
        series, cast(Callable[[str, object, float], int], sinal), strategy_id="api", version_id="1"
    )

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

    _audit_log(
        "executar_backtest",
        "backtest",
        user=current_user,
        details={
            "strategy": req.strategy,
            "params": req.params,
            "capital_inicial": req.capital_inicial,
            "num_operacoes": len(res.trade_ledger),
            "patrimonio_final": res.patrimonio_final,
        },
        outcome="success",
    )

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
        payoff=0.0,
        expectancia=m["expectancia"],
        sharpe=m["sharpe"],
        sortino=m["sortino"],
        calmar=calmar,
        patrimonio_serie=equity,
        trades=trades_out,
        reconciliado=res.reconciliado,
    )


@router.get("/opportunities", response_model=list[OpportunityOut])
async def list_opportunities(
    current_user: ViewerUser,
) -> list[OpportunityOut]:
    """Lista oportunidades com base em estratégias registradas e seus últimos backtests (VIEWER+).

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
    _audit_log("listar_oportunidades", "opportunities", user=current_user)
    return out


@router.get("/stocks/{ticker}")
async def stock_analysis(
    ticker: str,
    current_user: ViewerUser,
) -> dict[str, Any]:
    """Análise de uma ação específica (VIEWER+).

    Retorna estratégias registradas para o ticker e métricas da versão recomendada.
    Não inventa preços nem indicadores — apenas o que está no Knowledge Engine.
    """
    estrategias_ticker = [
        r for r in _knowledge_engine.listar_estrategias() if r.strategy.ativo == ticker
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
    _audit_log("analisar_acao", "stocks", user=current_user, details={"ticker": ticker})
    return resultado


__all__ = ["router"]
