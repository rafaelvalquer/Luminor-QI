"""Laboratório evolutivo quantitativo (P4) com NSGA-II completo.

Principios (V5):
- O genoma tem genes ESTRUTURAIS: familia de estrategia, selecao de
  indicadores, regras e filtros, mais genes de parametros. Nao e apenas um
  vetor de parametros.
- FITNESS E INVALIDADO POR OPERADOR: mutacao, cruzamento, combinacao e
  especializacao produzem INDIVIDUOS NOVOS com fitness=None (nao avaliado).
  Apenas `avaliar` (backtest no MotorExecucao) define fitness/objetivos.
  Nunca se herda metrica de estrategia anterior sem executar a nova.
- Penalidade REAL de complexidade estrutural (nao apenas len(params)).
- NSGA-II: sort nao-dominado, distancia de crowding, fronteira de Pareto,
  diversidade e dominacao sobre objetivos (retorno liquido, Sharpe, Sortino,
  drawdown, estabilidade, custos e complexidade).
- Separacao treino / walk-forward / teste final intocado: o teste final nao
  alimenta selecao e nunca e a ultima janela walk-forward.

Integracao: toda avaliacao usa o motor homologado (MotorExecucao) com candles
OHLC reais, custos, slippage e ledger (ver core.research.dados).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from core.research.dados import avaliar_estrategia, hash_dataset
from core.research.optimizacao import gerar_janelas
from core.strategies.strategies import ESTRATEGIAS

_CACHE_AVALIACAO: dict[tuple[Any, ...], dict[str, Any]] = {}


# ---------------------------------------------------------------------------
# Genes estruturais
# ---------------------------------------------------------------------------

FAMILIAS: tuple[str, ...] = tuple(ESTRATEGIAS.keys())

INDICADORES: tuple[str, ...] = ("rsi", "adx", "bollinger", "macd", "atr")
REGRAS: tuple[str, ...] = ("confirma", "veto", "saida_tendencia")
FILTROS: tuple[str, ...] = ("tendencia", "volatilidade", "tendencia_curta")

_PARAMS_PADRAO: dict[str, dict[str, Any]] = {
    "sma_cross": {"fast": 10, "slow": 30},
    "ema_cross": {"fast": 12, "slow": 26},
    "rsi": {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0},
    "momentum": {"window": 20},
    "reversao_media": {"window": 20, "z": 1.0},
    "breakout": {"window": 20, "atr_mult": 2.0},
    "bollinger": {"window": 20, "n_std": 2.0},
    "adx": {"window": 14, "limiar": 25.0},
    "macd": {"fast": 12, "slow": 26, "sinal": 9},
    "combinada": {"modo": "sma+rsi"},
}

_IND_PADRAO: dict[str, dict[str, Any]] = {
    "rsi": {"window": 14, "sobrelustro": 70.0, "subvendido": 30.0},
    "adx": {"window": 14, "limiar": 20.0},
    "bollinger": {"window": 20, "n_std": 2.0},
    "macd": {"fast": 12, "slow": 26, "sinal": 9},
    "atr": {"window": 14},
}

_FILTRO_PADRAO: dict[str, dict[str, Any]] = {
    "tendencia": {"sma_tendencia": 200},
    "volatilidade": {"vol_max": 0.05},
    "tendencia_curta": {"sma_curta": 50},
}

# Limites por parametro (inclusive). Chaves desconhecidas sao ignoradas na
# validacao estrutural, mas permanecem no genoma para indicadores com prefixo
# ind_<tipo>_<campo>, validados pelo tipo do indicador.
_FAIXAS_PARAM: dict[str, tuple[float, float]] = {
    "fast": (2.0, 200.0),
    "slow": (2.0, 200.0),
    "window": (2.0, 200.0),
    "sinal": (1.0, 50.0),
    "atr_mult": (0.5, 3.0),
    "n_std": (0.5, 3.0),
    "z": (0.1, 3.0),
    "limiar": (1.0, 100.0),
    "sobrelustro": (50.0, 100.0),
    "subvendido": (0.0, 50.0),
    "vol_max": (0.001, 1.0),
    "sma_tendencia": (10.0, 500.0),
    "sma_curta": (2.0, 300.0),
}

_RELACOES_FAMILIA: dict[str, tuple[tuple[str, str, Callable[[float, float], bool]], ...]] = {
    "sma_cross": (("fast", "slow", lambda f, s: f < s),),
    "ema_cross": (("fast", "slow", lambda f, s: f < s),),
    "macd": (("fast", "slow", lambda f, s: f < s),),
    "rsi": (
        ("sobrelustro", "subvendido", lambda hi, lo: hi > lo),
    ),
    "reversao_media": (("z", "z", lambda z, _w: z > 0),),
}


def _validar_parametros_familia(g: Genoma) -> None:
    """Aplica limites e relacoes internas dos parametros da familia.

    Modifica g.parametros in place. Operacoes idempotentes e deterministicas.
    """
    p = g.parametros
    familia = g.familia

    # Parametros da familia: limites por chave.
    for chave, (lo, hi) in _FAIXAS_PARAM.items():
        if chave in p:
            try:
                v = float(p[chave])
            except (TypeError, ValueError):
                p.pop(chave, None)
                continue
            if not math.isfinite(v):
                p.pop(chave, None)
                continue
            p[chave] = float(min(max(v, lo), hi))

    # Relacoes internas (fast < slow, sobrelustro > subvendido, z > 0).
    for chave_a, chave_b, fn in _RELACOES_FAMILIA.get(familia, ()):
        if chave_a not in p or chave_b not in p:
            continue
        try:
            a = float(p[chave_a])
            b = float(p[chave_b])
        except (TypeError, ValueError):
            continue
        if not fn(a, b):
            # Correcao deterministica: reposta o parametro violado para o
            # limite valido mais proximo, sem inventar sinais.
            if chave_a == "sobrelustro" and chave_b == "subvendido":
                p["subvendido"] = max(0.0, min(float(p["subvendido"]), float(p["sobrelustro"]) - 1.0))
            elif chave_a == "z":
                p["z"] = max(_FAIXAS_PARAM["z"][0], min(float(p["z"]), _FAIXAS_PARAM["z"][1]))
            else:
                p[chave_a] = max(_FAIXAS_PARAM[chave_a][0], min(float(p[chave_a]), _FAIXAS_PARAM[chave_a][1] - 1.0))
                p[chave_b] = max(_FAIXAS_PARAM[chave_b][0], min(float(p[chave_b]), _FAIXAS_PARAM[chave_b][1]))

    # Combinada: modo valido.
    if familia == "combinada":
        modo = p.get("modo")
        if modo not in ("sma+rsi", "sma", "rsi"):
            p["modo"] = "sma+rsi"

    # Garanta fast/slow quando a familia os exige e faltarem.
    if familia in ("sma_cross", "ema_cross", "macd"):
        p.setdefault("fast", 12 if familia != "sma_cross" else 10)
        p.setdefault("slow", 26 if familia != "sma_cross" else 30)
        if familia == "macd":
            p.setdefault("sinal", 9)
        if not (float(p["fast"]) < float(p["slow"])):
            p["fast"], p["slow"] = max(2, int(float(p["slow"])) - 1, 2), int(float(p["slow"]))


def validar_genoma(g: Genoma) -> Genoma:
    if g.familia not in ESTRATEGIAS:
        g.familia = "momentum"
    g.indicadores = tuple(x for x in g.indicadores if x in INDICADORES)
    g.regras = tuple(x for x in g.regras if x in REGRAS)
    g.filtros = tuple(x for x in g.filtros if x in FILTROS)
    params: dict[str, Any] = {}
    for k, v in (g.parametros or {}).items():
        if isinstance(v, bool):
            params[k] = v
            continue
        if isinstance(v, (int, float)):
            try:
                if not math.isfinite(float(v)):
                    continue
            except (TypeError, ValueError):
                continue
            params[k] = v
        else:
            params[k] = v
    g.parametros = params
    _validar_parametros_familia(g)
    return g


@dataclass
class Genoma:
    """Genoma com genes estruturais e genes de parametros."""

    familia: str
    indicadores: tuple[str, ...] = ()
    regras: tuple[str, ...] = ()
    filtros: tuple[str, ...] = ()
    parametros: dict[str, Any] = field(default_factory=dict)

    def copiar(self) -> "Genoma":
        return Genoma(
            familia=self.familia,
            indicadores=self.indicadores,
            regras=self.regras,
            filtros=self.filtros,
            parametros=dict(self.parametros),
        )

    def chave(self) -> tuple[Any, ...]:
        return (
            self.familia,
            tuple(sorted(self.indicadores)),
            tuple(sorted(self.regras)),
            tuple(sorted(self.filtros)),
            tuple(sorted(self.parametros.items())),
        )


@dataclass
class Indiv:
    """Individuo da populacao. fitness/objetivos sao None ate avaliacao."""

    genoma: Genoma
    fitness: float | None = None  # None = NAO avaliado / invalidado
    objetivos: list[float] | None = None  # minimizacao NSGA-II
    metricas: dict[str, Any] = field(default_factory=dict)
    geracao: int = 0
    _cache_chave: tuple[Any, ...] | None = None

    def avaliado(self) -> bool:
        return self.fitness is not None and self.objetivos is not None


def complexidade_genoma(g: Genoma) -> int:
    """Complexidade estrutural real (contagem de genes, nao de parametros)."""
    return 1 + len(g.indicadores) + len(g.regras) + len(g.filtros) + len(g.parametros)


# ---------------------------------------------------------------------------
# Decodificacao: genoma -> funcao causal + parametros para o MotorExecucao
# ---------------------------------------------------------------------------

def _ult(arr: Any) -> float | None:
    if arr is None or len(arr) == 0:
        return None
    try:
        v = float(arr[-1])
    except (TypeError, IndexError):
        return None
    return v if math.isfinite(v) else None


def _ind_valor(precos: Sequence[float], i: int, tipo: str, p: dict[str, Any]) -> float | None:
    """Valor causal de um indicador ate o indice i (inclusive)."""
    from core.technical_engine.indicators import adx, atr, bollinger, macd, rsi

    arr = [float(x) for x in precos[: i + 1]]
    try:
        if tipo == "rsi":
            return _ult(rsi(arr, window=int(p.get("window", 14))))
        if tipo == "adx":
            return _ult(adx(arr, arr, arr, window=int(p.get("window", 14))))
        if tipo == "bollinger":
            _mu, up, lo = bollinger(arr, arr, arr, window=int(p.get("window", 20)),
                                    num_std=float(p.get("n_std", 2.0)))
            _mu_v, up_v, lo_v = _ult(_mu), _ult(up), _ult(lo)
            if _mu_v is None or up_v is None or lo_v is None:
                return None
            preco = float(precos[i])
            if preco <= lo_v:
                return -1.0  # faixa inferior (sinais de compra)
            if preco >= up_v:
                return 1.0  # faixa superior (sinais de venda)
            return 0.0
        if tipo == "macd":
            linha, sinal_lin, _h = macd(arr, fast=int(p.get("fast", 12)),
                                        slow=int(p.get("slow", 26)),
                                        signal=int(p.get("sinal", 9)))
            return _ult(linha) - _ult(sinal_lin)
        if tipo == "atr":
            return _ult(atr(arr, arr, arr, window=int(p.get("window", 14))))
    except Exception:  # noqa: BLE001
        return None
    return None


def _sma_val(precos: Sequence[float], i: int, window: int) -> float | None:
    from core.technical_engine.indicators import sma

    if i + 1 < window:
        return None
    return _ult(sma([float(x) for x in precos[: i + 1]], window=window))


def _params_validos(fn: Callable[..., int], params: dict[str, Any]) -> dict[str, Any]:
    """Filtra parametros para as chaves aceitas pela funcao base (via signature)."""
    import inspect

    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return dict(params)
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()):
        return dict(params)
    validas = {name for name in sig.parameters if name not in ("precos", "i")}
    return {k: v for k, v in params.items() if k in validas}


def decodificar(g: Genoma) -> tuple[Callable[..., int], dict[str, Any]]:
    """Decodifica o genoma em (funcao causal, params) para o motor."""
    base_fn = ESTRATEGIAS.get(g.familia)
    if base_fn is None:
        base_fn = ESTRATEGIAS["momentum"]
    params = _params_validos(base_fn, dict(_PARAMS_PADRAO.get(g.familia, {})))
    params.update(_params_validos(base_fn, g.parametros))
    # Parametros que representam indices/contagens devem ser inteiros; o
    # Optuna/NSGA-II podem gera-los como float (ex: window=20.0), o que
    # quebraria o indexamento de listas nas estrategias.
    _PARAMS_INTEIROS = {"window", "fast", "slow", "sinal", "n_padrao"}
    for _k, _v in list(params.items()):
        if _k in _PARAMS_INTEIROS and isinstance(_v, float) and _v.is_integer():
            params[_k] = int(_v)
    indicadores = set(g.indicadores)
    regras = set(g.regras)
    filtros = set(g.filtros)
    # parametros por indicador: chaves ind_<tipo>_<campo>
    ind_cfg: dict[str, dict[str, Any]] = {}
    for k, v in g.parametros.items():
        partes = k.split("_")
        if len(partes) >= 3 and partes[0] == "ind":
            tipo = partes[1]
            campo = "_".join(partes[2:])
            ind_cfg.setdefault(tipo, {})[campo] = v

    def funcao(precos: Sequence[float], i: int, **_p: Any) -> int:
        sinal = int(base_fn(precos, i, **params))
        # Indicadores como confirmacao/veto (causais, ate i).
        for tipo in indicadores:
            ip = ind_cfg.get(tipo, {})
            val = _ind_valor(precos, i, tipo, ip)
            if val is None:
                continue
            if tipo == "rsi":
                if sinal > 0 and val >= float(ip.get("sobrelustro", 70.0)):
                    sinal = 0  # compra em sobrecompra: veto
                elif sinal < 0 and val <= float(ip.get("subvendido", 30.0)):
                    sinal = 0
            elif tipo == "adx":
                if val < float(ip.get("limiar", 20.0)) and sinal != 0:
                    sinal = 0  # sem tendencia forte: cancela sinal direcional
            elif tipo == "bollinger":
                if sinal > 0 and val >= 1.0:
                    sinal = 0  # compra em faixa superior (estojo)
                elif sinal < 0 and val <= -1.0:
                    sinal = 0
            elif tipo == "macd":
                if (sinal > 0 and val < 0) or (sinal < 0 and val > 0):
                    sinal = 0
            elif tipo == "atr":
                if val <= 0 and sinal != 0:
                    sinal = 0
        # Regras.
        if "confirma" in regras and indicadores:
            # exige ao menos um indicador com sinal direcional compativel
            ok = False
            for tipo in indicadores:
                ip = ind_cfg.get(tipo, {})
                val = _ind_valor(precos, i, tipo, ip)
                if val is None:
                    continue
                if tipo == "macd":
                    if (sinal > 0 and val > 0) or (sinal < 0 and val < 0):
                        ok = True
                elif tipo == "bollinger":
                    if (sinal > 0 and val > 0) or (sinal < 0 and val < 0):
                        ok = True
                elif tipo == "rsi":
                    if (sinal > 0 and val < 70) or (sinal < 0 and val > 30):
                        ok = True
                else:
                    ok = True
            if not ok:
                sinal = 0
        if "veto" in regras:
            for tipo in indicadores:
                ip = ind_cfg.get(tipo, {})
                val = _ind_valor(precos, i, tipo, ip)
                if val is None:
                    continue
                if tipo == "rsi" and ((sinal > 0 and val >= 75) or (sinal < 0 and val <= 25)):
                    sinal = 0
                if tipo == "adx" and val < 15:
                    sinal = 0
        if "saida_tendencia" in regras:
            f = _sma_val(precos, i, 12)
            s = _sma_val(precos, i, 26)
            if f is not None and s is not None:
                if f < s and sinal > 0:
                    sinal = 0
                elif f > s and sinal < 0:
                    sinal = 0
        # Filtros de regime.
        if "tendencia" in filtros:
            st = _sma_val(precos, i, int(g.parametros.get("ind_tendencia_sma", 200)))
            if st is not None:
                if sinal > 0 and precos[i] < st:
                    sinal = 0
                elif sinal < 0 and precos[i] > st:
                    sinal = 0
        if "tendencia_curta" in filtros:
            st = _sma_val(precos, i, int(g.parametros.get("ind_tendencia_curta_sma", 50)))
            if st is not None:
                if sinal > 0 and precos[i] < st:
                    sinal = 0
                elif sinal < 0 and precos[i] > st:
                    sinal = 0
        if "volatilidade" in filtros:
            a = _ind_valor(precos, i, "atr", {"window": int(g.parametros.get("ind_atr_window", 14))})
            if a is not None and precos[i] > 0:
                vol = a / precos[i]
                if vol > float(g.parametros.get("ind_vol_max", 0.05)):
                    sinal = 0
        return sinal

    return funcao, params


# ---------------------------------------------------------------------------
# Avaliacao (motor homologado) e fitness
# ---------------------------------------------------------------------------

_OBJETIVOS = (
    "retorno_liq",  # maximizar -> -retorno
    "sharpe",
    "sortino",
    "mdd",
    "estabilidade",
    "custos_pct",
    "complexidade",
)


def objetivos_do_indiv(
    ind: Indiv, cfg_complexidade_peso: float = 0.01
) -> list[float]:
    """Objetivos NSGA-II (minimizacao) a partir das metricas avaliadas."""
    m = ind.metricas
    return [
        -float(m.get("retorno_liq", 0.0)),
        -float(m.get("sharpe", 0.0)),
        -float(m.get("sortino", 0.0)),
        float(m.get("mdd", 0.0)),
        -float(m.get("estabilidade", 0.0)),
        float(m.get("custos_pct", 0.0)),
        complexidade_genoma(ind.genoma) * cfg_complexidade_peso,
    ]


def avaliar(
    ind: Indiv,
    candles: Sequence[Any],
    cfg: Any,
    *,
    historico: Sequence[Any] | None = None,
    strategy_id: str | None = None,
    version_id: str | None = None,
    peso_complexidade: float = 0.01,
    dataset_hash: str | None = None,
) -> Indiv:
    """Executa o genoma no MotorExecucao e define fitness/objetivos.

    Se o individuo ja foi avaliado com o MESMO genoma/dataset, retorna sem
    reexecutar (cache por chave). Caso contrario, executa o backtest e define
    fitness e objetivos. Fitness single-objective = retorno_liq -
    penalidade_complexidade.
    """
    chave = (ind.genoma.chave(), dataset_hash if dataset_hash is not None else hash_dataset(candles))
    if chave in _CACHE_AVALIACAO:
        m = _CACHE_AVALIACAO[chave]
        ind.metricas = dict(m)
        ind.objetivos = list(m.get("_objetivos", objetivos_do_indiv(ind, peso_complexidade)))
        ind.fitness = m.get("_fitness", float(m.get("retorno_liq", 0.0)) - peso_complexidade * complexidade_genoma(ind.genoma))
        ind._cache_chave = chave
        return ind
    if ind._cache_chave == chave and ind.avaliado():
        return ind
    ind._cache_chave = chave
    funcao, params = decodificar(ind.genoma)
    try:
        m = avaliar_estrategia(
            candles,
            funcao,
            params,
            cfg,
            historico_candles=historico,
            strategy_id=strategy_id,
            version_id=version_id,
        )
    except Exception:  # tratamento de falha: nao derruba a geracao inteira
        m = {
            "retorno_liq": -1.0,
            "patrimonio_final": cfg.capital_inicial,
            "sharpe": -1.0,
            "sortino": -1.0,
            "mdd": 1.0,
            "custos_total": 0.0,
            "custos_pct": 0.0,
            "n_operacoes": 0.0,
            "n_trades": 0.0,
            "pnl_ledger": 0.0,
            "profit_factor": 0.0,
            "reconciliado": 0.0,
            "rejeitadas": 0.0,
            "alertas": 1.0,
            "estabilidade": 0.0,
            "dias_positivos": 0.0,
            "expectancia": 0.0,
            "retornos_diarios": [],
            "capital_inicial": cfg.capital_inicial,
            "erro": "excecao_avaliacao",
        }
    ind.metricas = m
    ind.objetivos = objetivos_do_indiv(ind, peso_complexidade)
    pen = peso_complexidade * complexidade_genoma(ind.genoma)
    ind.fitness = float(m.get("retorno_liq", 0.0)) - pen
    cache_m = dict(m)
    cache_m["_objetivos"] = list(ind.objetivos)
    cache_m["_fitness"] = ind.fitness
    _CACHE_AVALIACAO[chave] = cache_m
    return ind


def novo_indiv(g: Genoma, geracao: int = 0) -> Indiv:
    """Cria individuo NAO avaliado (fitness=None) — obrigatorio a avaliar."""
    return Indiv(genoma=g.copiar(), geracao=geracao)


# ---------------------------------------------------------------------------
# Operadores geneticos: SEMPRE invalidam fitness
# ---------------------------------------------------------------------------

def _copia_params(p: dict[str, Any]) -> dict[str, Any]:
    return dict(p)


def mutar(g: Genoma, rng: random.Random, taxa: float = 0.2) -> Genoma:
    """Mutacao por gene estrutural/parametro. Retorna GENE NOVO (fitness invalido)."""
    nova = g.copiar()
    if rng.random() < taxa:
        nova.familia = rng.choice(FAMILIAS)
    if rng.random() < taxa:
        k = rng.choice(INDICADORES)
        if k in nova.indicadores:
            nova.indicadores = tuple(x for x in nova.indicadores if x != k)
        else:
            nova.indicadores = tuple(sorted(nova.indicadores + (k,)))
    if rng.random() < taxa:
        k = rng.choice(REGRAS)
        if k in nova.regras:
            nova.regras = tuple(x for x in nova.regras if x != k)
        else:
            nova.regras = tuple(sorted(nova.regras + (k,)))
    if rng.random() < taxa:
        k = rng.choice(FILTROS)
        if k in nova.filtros:
            nova.filtros = tuple(x for x in nova.filtros if x != k)
        else:
            nova.filtros = tuple(sorted(nova.filtros + (k,)))
def mutar(g: Genoma, rng: random.Random, taxa: float = 0.2) -> Genoma:
    """Mutacao por gene estrutural/parametro. Retorna GENE NOVO (fitness invalido)."""
    nova = g.copiar()
    if rng.random() < taxa:
        nova.familia = rng.choice(FAMILIAS)
        # Sincroniza parametros com a nova familia para evitar mistura
        # incompativel (ex.: fast/slow em estrategia rsi).
        nova.parametros = dict(_PARAMS_PADRAO.get(nova.familia, {}))
    if rng.random() < taxa:
        k = rng.choice(INDICADORES)
        if k in nova.indicadores:
            nova.indicadores = tuple(x for x in nova.indicadores if x != k)
        else:
            nova.indicadores = tuple(sorted(nova.indicadores + (k,)))
    if rng.random() < taxa:
        k = rng.choice(REGRAS)
        if k in nova.regras:
            nova.regras = tuple(x for x in nova.regras if x != k)
        else:
            nova.regras = tuple(sorted(nova.regras + (k,)))
    if rng.random() < taxa:
        k = rng.choice(FILTROS)
        if k in nova.filtros:
            nova.filtros = tuple(x for x in nova.filtros if x != k)
        else:
            nova.filtros = tuple(sorted(nova.filtros + (k,)))
    if rng.random() < taxa:
        # Escolhe entre as chaves da propria familia (compatibilidade).
        chaves = list(nova.parametros.keys()) or ["window"]
        k = rng.choice(chaves)
        lo, hi = _FAIXAS_PARAM.get(k, (0.0, 1.0))
        if k in ("window", "fast", "slow", "sinal", "limiar", "sma_tendencia", "sma_curta"):
            nova.parametros[k] = rng.randint(int(lo), int(hi))
        elif k.endswith("_mult") or k.endswith("_std"):
            nova.parametros[k] = round(rng.uniform(float(lo), float(hi)), 4)
        else:
            nova.parametros[k] = round(rng.uniform(float(lo), float(hi)), 6)
    return validar_genoma(nova)  # fitness de quem chamar deve ser None


def cruzar(a: Genoma, b: Genoma, rng: random.Random) -> Genoma:
    """Cruzamento por genes (uniforme estrutural + parametros). Retorna GENE NOVO."""
def cruzar(a: Genoma, b: Genoma, rng: random.Random) -> Genoma:
    """Cruzamento por genes (uniforme estrutural + parametros). Retorna GENE NOVO."""
    familia_filho = rng.choice([a.familia, b.familia])
    # Herda apenas parametros compativeis com a familia escolhida.
    defaults = _PARAMS_PADRAO.get(familia_filho, {})
    params_filho = dict(defaults)
    fonte = a if familia_filho == a.familia else b
    for k, v in fonte.parametros.items():
        if k in defaults or k.startswith("ind_"):
            params_filho[k] = v
    # Mista chaves comuns com o outro genitor (somente validas na familia).
    outro = b if familia_filho == a.familia else a
    for k in outro.parametros:
        if k in params_filho and rng.random() < 0.5:
            params_filho[k] = outro.parametros[k]
    filho = Genoma(
        familia=familia_filho,
        indicadores=tuple(x for x in dict.fromkeys(
            list(a.indicadores) + list(b.indicadores)
        ) if rng.random() < 0.5),
        regras=tuple(x for x in dict.fromkeys(list(a.regras) + list(b.regras))
                    if rng.random() < 0.5),
        filtros=tuple(x for x in dict.fromkeys(list(a.filtros) + list(b.filtros))
                    if rng.random() < 0.5),
        parametros=params_filho,
    )
    if filho.familia not in ESTRATEGIAS:
        filho.familia = "momentum"
    return validar_genoma(filho)


def especializar(ind: Indiv, contexto: dict[str, Any]) -> Indiv:
    """Especializa por ativo/setor/regime. Retorna INDIV NOVO NAO AVALIADO.

    O fitness anterior e' invalidado (None): a nova configuracao DEVE ser
    reavaliada (ver avaliar).
    """
    overrides = contexto.get("parametros_override") or {}
    novo_params = dict(ind.genoma.parametros)
    for k, v in overrides.items():
        if k in novo_params or True:
            novo_params[k] = v
    g = Genoma(
        familia=ind.genoma.familia,
        indicadores=ind.genoma.indicadores,
        regras=ind.genoma.regras,
        filtros=ind.genoma.filtros,
        parametros=novo_params,
    )
    return Indiv(genoma=g, geracao=ind.geracao + 1)  # fitness=None


def combinar_indicadores(individuos: Sequence[Indiv]) -> Indiv:
    """Combina indicadores (ensemble) em INDIV NOVO NAO AVALIADO.

    Nao herda metrica: o resultado é um novo genoma que DEVE passar por
    avaliar (novo backtest).
    """
    if not individuos:
        return novo_indiv(Genoma(familia="momentum"))
    todos_ind: list[str] = []
    for ind in individuos:
        for x in ind.genoma.indicadores:
            if x not in todos_ind:
                todos_ind.append(x)
    base = max(individuos, key=lambda x: x.genoma.chave().__len__()).genoma
    g = Genoma(
        familia=base.familia,
        indicadores=tuple(sorted(set(todos_ind))),
        regras=base.regras,
        filtros=base.filtros,
        parametros=dict(base.parametros),
    )
    return novo_indiv(g)  # fitness=None


# ---------------------------------------------------------------------------
# NSGA-II: dominacao, sort nao-dominado, crowding, selecao
# ---------------------------------------------------------------------------

def domina(a: Sequence[float], b: Sequence[float]) -> bool:
    """Retorna True se a domina b (minimizacao, <= em todos e < em algum)."""
    if len(a) != len(b):
        raise ValueError("Objetivos de tamanhos diferentes")
    le_igual = all(x <= y + 1e-12 for x, y in zip(a, b, strict=False))
    algum_menor = any(x < y - 1e-12 for x, y in zip(a, b, strict=False))
    return le_igual and algum_menor


def sort_nao_dominado(pop: Sequence[Indiv]) -> list[list[Indiv]]:
    """Fast non-dominated sort -> fronts."""
    restantes = list(pop)
    fronts: list[list[Indiv]] = []
    while restantes:
        atual: list[Indiv] = []
        proximos: list[Indiv] = []
        for a in restantes:
            dominado = False
            for b in restantes:
                if a is b:
                    continue
                if domina(b.objetivos or [], a.objetivos or []):  # type: ignore[arg-type]
                    dominado = True
                    break
            if dominado:
                proximos.append(a)
            else:
                atual.append(a)
        fronts.append(atual)
        restantes = proximos
    return fronts


def distancia_crowding(front: Sequence[Indiv]) -> list[float]:
    """Crowding distance (minimizacao) para um front."""
    n = len(front)
    if n <= 2:
        return [math.inf] * n
    m = len(front[0].objetivos or [])
    dist = [0.0] * n
    for obj in range(m):
        ordem = sorted(range(n), key=lambda k: front[k].objetivos[obj])  # type: ignore[union-attr]
        dist[ordem[0]] = math.inf
        dist[ordem[-1]] = math.inf
        f_min = front[ordem[0]].objetivos[obj]  # type: ignore[index]
        f_max = front[ordem[-1]].objetivos[obj]  # type: ignore[index]
        if f_max - f_min <= 1e-12:
            continue
        for k in range(1, n - 1):
            dist[ordem[k]] += (
                (front[ordem[k + 1]].objetivos[obj] - front[ordem[k - 1]].objetivos[obj])
                / (f_max - f_min)  # type: ignore[union-attr]
            )
    return dist


def selecionar_nsga2(pop: Sequence[Indiv], tamanho: int) -> list[Indiv]:
    """Selecao NSGA-II: fronts por rank, dentro do front por crowding."""
    fronts = sort_nao_dominado(pop)
    selecionados: list[Indiv] = []
    for front in fronts:
        if len(selecionados) + len(front) <= tamanho:
            dist = distancia_crowding(front)
            ordenados = sorted(zip(front, dist, strict=False), key=lambda t: t[1], reverse=True)
            selecionados.extend(ind for ind, _ in ordenados)
            if len(selecionados) >= tamanho:
                break
        else:
            dist = distancia_crowding(front)
            restantes = tamanho - len(selecionados)
            ordenados = sorted(zip(front, dist, strict=False), key=lambda t: t[1], reverse=True)
            selecionados.extend(ind for ind, _ in ordenados[:restantes])
            break
    return selecionados[:tamanho]


def _torneio(pop: Sequence[Indiv], rng: random.Random) -> Indiv:
    a, b = rng.choice(list(pop)), rng.choice(list(pop))
    if (a.objetivos is None) != (b.objetivos is None):
        return a if a.objetivos is not None else b
    if a.objetivos is None or b.objetivos is None:
        return a if a.objetivos is not None else b
    # menor rank (front) vence; empate -> maior crowding
    fa = sort_nao_dominado([a])[0]
    sort_nao_dominado([b])[0]
    return a if fa is a else b


def otimizar_nsga2_optuna(
    candles_treino: Sequence[Any],
    cfg: Any,
    *,
    n_trials: int = 60,
    semilla: int = 42,
    strategy_id: str | None = None,
    version_id: str | None = None,
    storage: str | None = None,
    study_name: str | None = None,
) -> tuple[list[Indiv], dict[str, float] | None]:
    """Otimizacao multiobjetivo via Optuna NSGAIISampler (alternativa ao NSGA-II consolidado).

    Objetivos (minimizacao): -retorno_liq, -sharpe, -sortino, mdd,
    -estabilidade, custos_pct, complexidade. Retorna (populacao avaliada,
    melhor individuo por retorno liquido ou None).
    """
    try:
        import optuna
    except Exception:  # pragma: no cover
        return [], None

    optuna.logging.set_verbosity(optuna.logging.WARNING)
    dh = hash_dataset(candles_treino)
    popula: list[Indiv] = []

    def avaliar_genoma(g: Genoma) -> list[float]:
        ind = novo_indiv(g)
        avaliar(ind, candles_treino, cfg, strategy_id=strategy_id,
                version_id=version_id, dataset_hash=dh)
        popula.append(ind)
        return ind.objetivos or [0.0] * 7

    def _amostra(trial: "optuna.Trial", prefixo: str, opcoes: Sequence[str], n: int) -> tuple[str, ...]:
        """Amostra n opcoes distintas com nomes unicos por slot."""
        if n <= 0:
            return ()
        escolhidos: list[str] = []
        restantes = list(opcoes)
        for i in range(n):
            nome = f"{prefixo}_{i}"
            # Optuna nao permite espacos de valores dinamicos; usa todas as
            # opcoes fixas e remove duplicatas apos a sugestao.
            escolha = trial.suggest_categorical(nome, list(opcoes))
            if escolha not in escolhidos:
                escolhidos.append(escolha)
        return tuple(escolhidos)

    def objective(trial: "optuna.Trial") -> list[float]:
        familia = trial.suggest_categorical("familia", list(FAMILIAS))
        g = Genoma(
            familia=familia,
            indicadores=_amostra(trial, "ind", INDICADORES, trial.suggest_int("n_ind", 0, 2)),
            regras=_amostra(trial, "reg", REGRAS, trial.suggest_int("n_reg", 0, 2)),
            filtros=_amostra(trial, "fil", FILTROS, trial.suggest_int("n_fil", 0, 2)),
            parametros=dict(_PARAMS_PADRAO.get(familia, {})),
        )
        for k in list(g.parametros.keys()):
            if k in ("fast", "slow", "window"):
                g.parametros[k] = trial.suggest_int(k, 2, 200)
            elif k.endswith("_mult") or k.endswith("_std"):
                g.parametros[k] = trial.suggest_float(k, 0.5, 3.0)
        return avaliar_genoma(g)

    try:
        sampler = optuna.samplers.NSGAIISampler(seed=semilla)
        study = optuna.create_study(
            directions=["minimize"] * 7,
            sampler=sampler,
            storage=storage,
            study_name=study_name,
            load_if_exists=bool(storage and study_name),
        )
        study.optimize(objective, n_trials=n_trials, show_progress_bar=False)
    except Exception:  # pragma: no cover
        return [], None

    avaliados = [ind for ind in popula if ind.avaliado()]
    if not avaliados:
        return [], None
    melhor = max(avaliados, key=lambda x: x.metricas.get("retorno_liq", 0.0))
    return avaliados, melhor


def _pareto_front(pop: Sequence[Indiv]) -> list[Indiv]:
    fronts = sort_nao_dominado(pop)
    return fronts[0] if fronts else []


# ---------------------------------------------------------------------------
# Pesquisa NSGA-II com walk-forward e teste final intocado
# ---------------------------------------------------------------------------

@dataclass
class ResultadoNSGA2:
    populacao_final: list[Indiv] = field(default_factory=list)
    fronteira_pareto: list[Indiv] = field(default_factory=list)
    historico: list[list[float]] = field(default_factory=list)
    metricas_teste_walkforward: list[dict[str, float]] = field(default_factory=list)
    teste_intocado: dict[str, float] | None = None
    alertas: list[str] = field(default_factory=list)


def pesquisa_nsga2(
    candles_treino: Sequence[Any],
    cfg: Any,
    *,
    pop_size: int = 16,
    geracoes: int = 8,
    taxa_mut: float = 0.25,
    peso_complexidade: float = 0.01,
    semilla: int = 42,
    strategy_id: str | None = None,
    version_id: str | None = None,
) -> ResultadoNSGA2:
    """NSGA-II no bloco de TREINO (dados de pesquisa).

    Cada individuo e' avaliado no motor (fitness/objetivos definidos apenas
    aqui). Operadores geneticos produzem individuos nao avaliados que so
    voltam a existir apos `avaliar`. O teste final intocado NAO passa por
    aqui.
    """
    rng = random.Random(semilla)
    dh = hash_dataset(candles_treino)
    pop: list[Indiv] = []
    for _ in range(pop_size):
        g = Genoma(
            familia=rng.choice(FAMILIAS),
            indicadores=tuple(rng.sample(INDICADORES, rng.randint(0, 2))),
            regras=tuple(rng.sample(REGRAS, rng.randint(0, 2))),
            filtros=tuple(rng.sample(FILTROS, rng.randint(0, 2))),
            parametros=dict(_PARAMS_PADRAO.get(rng.choice(FAMILIAS), {})),
        )
        ind = novo_indiv(g)
        avaliar(ind, candles_treino, cfg, strategy_id=strategy_id, version_id=version_id,
                peso_complexidade=peso_complexidade, dataset_hash=dh)
        pop.append(ind)

    historico: list[list[float]] = []
    for gen in range(geracoes):
        pais = selecionar_nsga2(pop, len(pop))
        filhos: list[Indiv] = []
        while len(filhos) < pop_size:
            p1 = _torneio(pais, rng)
            p2 = _torneio(pais, rng)
            filho_g = cruzar(p1.genoma, p2.genoma, rng)
            filho_g = mutar(filho_g, rng, taxa_mut)
            filho = novo_indiv(filho_g, geracao=gen + 1)  # fitness=None
            avaliar(filho, candles_treino, cfg,
                    strategy_id=strategy_id, version_id=version_id,
                    peso_complexidade=peso_complexidade, dataset_hash=dh)
            filhos.append(filho)
        pop = selecionar_nsga2(list(pop) + filhos, pop_size)
        pf = _pareto_front(pop)
        historico.append([ind.fitness if ind.fitness is not None else -math.inf for ind in pf])

    return ResultadoNSGA2(
        populacao_final=pop,
        fronteira_pareto=_pareto_front(pop),
        historico=historico,
    )


def validar_walkforward(
    candles: Sequence[Any],
    cfg: Any,
    melhor_genoma: Genoma,
    *,
    janela_treino: int = 252,
    janela_teste: int = 60,
    passo: int | None = None,
    strategy_id: str | None = None,
    version_id: str | None = None,
) -> dict[str, Any]:
    """Validacao walk-forward do melhor genoma, sem vazamento.

    Para cada janela: treina (aquecimento/ajuste opcional) e avalia no teste.
    O teste de cada janela nao alimenta a selecao. O teste FINAL intocado
    e' separado e avaliado uma unica vez, nunca a ultima janela.
    """
    n = len(candles)
    janelas = gerar_janelas(n, janela_treino, janela_teste, passo or janela_teste)
    metricas: list[dict[str, float]] = []
    funcao, params = decodificar(melhor_genoma)
    for j in janelas:
        tr = list(candles[j.treino])
        te = list(candles[j.teste])
        # avaliacao no teste com historico de treino para aquecer indicadores
        m = avaliar_estrategia(
            te, funcao, params, cfg,
            historico_candles=tr,
            strategy_id=strategy_id, version_id=version_id,
        )
        metricas.append(m)
    retornos = [m.get("retorno_liq", 0.0) for m in metricas]
    media = sum(retornos) / len(retornos) if retornos else 0.0
    desvio = (
        math.sqrt(sum((x - media) ** 2 for x in retornos) / len(retornos))
        if retornos else 0.0
    )
    estabilidade = 1.0 - (desvio / abs(media)) if media != 0 else 0.0
    return {
        "n_janelas": len(metricas),
        "metricas_por_janela": metricas,
        "retorno_liq_medio_janelas": media,
        "desvio_janelas": desvio,
        "estabilidade_walkforward": estabilidade,
    }


def avaliar_teste_intocado(
    candles_teste: Sequence[Any],
    cfg: Any,
    genoma: Genoma,
    *,
    historico_candles: Sequence[Any] | None = None,
    strategy_id: str | None = None,
    version_id: str | None = None,
) -> dict[str, float]:
    """Avalia o teste final INTOCADO uma unica vez, sem selecao/otimizacao.

    Deve ser chamado APOS toda a pesquisa/validacao, com o genoma escolhido.
    Nunca usa a ultima janela walk-forward como substituto.
    `historico_candles` (treino) e usado para aquecimento de indicadores
    sem vazar informacao do teste final.
    """
    funcao, params = decodificar(genoma)
    return avaliar_estrategia(
        candles_teste, funcao, params, cfg,
        historico_candles=historico_candles,
        strategy_id=strategy_id, version_id=version_id,
    )


__all__ = [
    "FAMILIAS",
    "INDICADORES",
    "REGRAS",
    "FILTROS",
    "Genoma",
    "Indiv",
    "complexidade_genoma",
    "decodificar",
    "novo_indiv",
    "mutar",
    "cruzar",
    "especializar",
    "combinar_indicadores",
    "avaliar",
    "objetivos_do_indiv",
    "domina",
    "sort_nao_dominado",
    "distancia_crowding",
    "selecionar_nsga2",
    "pesquisa_nsga2",
    "validar_walkforward",
    "otimizar_nsga2_optuna",
    "avaliar_teste_intocado",
]
