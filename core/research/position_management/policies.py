"""V7.3 — Adaptive Position Management (APM) Lab.

Gerenciamento adaptativo de posicoes: scale-out parcial, trailing stop,
break-even financeiro, recuperacao de capital, protecao de MFE, e metrics
(MFE/MAE, eficiencia de saida, estados de ciclo de vida).

Integracao: as politicas alimentam um `gestor` que e passado ao MotorExecucao
(`executar(..., gestor=...)`) — NAO cria motor independente. Usam
`_Estado.processar_parcial` (venda parcial reconciliada) e o mesmo caixa/posicoes
/ledger. Causalidade: acoes no bar atual usando dados do bar (fechamento para
scale-out/protecao), sem olhar futuro.

Politicas configuraveis; percentuais/alvos NAO sao definitivos (hipoteses).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from core.execution.engine import _Estado


@dataclass
class ScaleOutPolicy:
    """Realizacoes parciais em altos cumulativos (percentual da POSICAO ORIGINAL)."""
    alvos: list[float] = None      # ex. [0.03, 0.06, 0.10] (retorno vs entrada)
    percentuais: list[float] = None  # ex. [0.30, 0.30, 0.40] (fração da original)
    # Se percentuais None, repartit igualmente entre os alvos (exceto o ultimo que
    # deixa o resto). Percentuais da posicao original; soma <= 1.

    def __post_init__(self):
        if self.alvos is None:
            self.alvos = [0.03, 0.06, 0.10]
        if self.percentuais is None:
            n = len(self.alvos)
            self.percentuais = [1.0 / n] * (n - 1) + [1.0 - (n - 1) / n]
        # normaliza: percentuais sao frações da POSICAO ORIGINAL, soma <= 1
        s = sum(self.percentuais)
        if s > 1.0:
            self.percentuais = [p / s for p in self.percentuais]


@dataclass
class TrailingStopPolicy:
    """Trailing stop: stop = preco_peak * (1 - distancia) (percentual ou ATR proxy)."""
    distancia: float = 0.05       # 5% do pico
    ativapor_ganho: float = 0.0  # so ativa apos ganho de X (0 = sempre)


@dataclass
class BreakEvenPolicy:
    """Move stop para ponto de equilíbrio financeiro apos ganho de X (cobre custos)."""
    ativapor_ganho: float = 0.05
    incluir_custos: bool = True


@dataclass
class CapitalRecoveryPolicy:
    """Realiza parcialmente para recuperar fracao do capital inicial da operacao."""
    alvos: list[float] = None  # fracoes do capital investido a recuperar (ex. 0.25,0.5,1.0)

    def __post_init__(self):
        if self.alvos is None:
            self.alvos = [1.0]


@dataclass
class APMConfig:
    scale_out: ScaleOutPolicy | None = None
    trailing: TrailingStopPolicy | None = None
    breakeven: BreakEvenPolicy | None = None
    capital_recovery: CapitalRecoveryPolicy | None = None
    # ordem de aplicacao por bar: scale-out (ganho), trailing/breakeven (stop),
    # capital recovery (recuperacao). Executado em sequencia causal no bar.

    def __post_init__(self):
        # opt-in: padrao DESATIVADO (None); aplica o que for configurado
        if self.scale_out is None:
            self.scale_out = None
        if self.trailing is None:
            self.trailing = None
        if self.breakeven is None:
            self.breakeven = None
        if self.capital_recovery is None:
            self.capital_recovery = None


# estado interno por ticker no gestor
@dataclass
class _PosState:
    entrada: float
    qtd_inicial: float
    pico: float
    scaleout_feito: list = field(default_factory=list)  # indices de alvo realizados
    recovery_feito: list = field(default_factory=list)
    stop: float | None = None


class GestorAPM:
    """Gestor que se acopla ao MotorExecucao via `gestor=`.

    Manter estado por ticker (entrada, pico, alvos realizados). A cada bar, para
    cada posicao aberta, aplica (em ordem): scale-out, capital recovery, trailing
    stop, break-even. Vendas parcial/integral via estado.processar_parcial/processar.
    """

    def __init__(self, cfg: APMConfig):
        self.cfg = cfg
        self._state: dict[str, _PosState] = {}

    def __call__(self, estado: _Estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts):
        for ticker in list(estado.posicoes.keys()):
            st_pos = estado.posicoes.get(ticker)
            if st_pos is None:
                continue
            e = self._state.setdefault(ticker, _PosState(
                entrada=st_pos.preco_medio, qtd_inicial=st_pos.quantidade,
                pico=st_pos.preco_medio, stop=estado.estado.get(ticker, {}).get("stop")))
            preco_fech = precos_ts.get(ticker)
            if preco_fech is None:
                continue
            # atualiza pico (maxima do bar, mas protecao usa fechamento para ser
            # conservador quanto a sequencia intra-bar; usa maxima para pico realizavel)
            e.pico = max(e.pico, altas_ts.get(ticker, preco_fech))
            # 1) scale-out por alvos de retorno
            if self.cfg.scale_out is not None:
                self._aplicar_scale_out(estado, ticker, e, preco_fech, ts)
            # 2) recuperacao de capital (fracao do capital investido)
            if self.cfg.capital_recovery is not None:
                self._aplicar_recovery(estado, ticker, e, preco_fech, ts)
            # 3) trailing stop / break-even ajustam o stop; se bar low <= stop -> fecha
            self._ajustar_stops(estado, ticker, e, preco_fech, baixas_ts.get(ticker), ts)

    def _aplicar_scale_out(self, estado, ticker, e, preco, ts):
        so = self.cfg.scale_out
        for i, (alvo, pct) in enumerate(zip(so.alvos, so.percentuais)):
            if i in e.scaleout_feito:
                continue
            if preco >= e.entrada * (1 + alvo):
                if estado.processar_parcial(ticker, pct, preco, ts, motivo=f"scaleout_{i}"):
                    e.scaleout_feito.append(i)
                    # re-le state (qtd pode ter mudado); atualiza pico/stop base
                    st = estado.estado.get(ticker)
                    if st:
                        e.stop = st.get("stop")

    def _aplicar_recovery(self, estado, ticker, e, preco, ts):
        cr = self.cfg.capital_recovery
        capital_inv = e.entrada * e.qtd_inicial
        for i, alvo in enumerate(cr.alvos):
            if i in e.recovery_feito:
                continue
            lucro = (preco - e.entrada) * e.qtd_inicial
            if lucro >= alvo * capital_inv:
                # realiza o suficiente para recuperar esse alvo (aproximado pela posicao atual)
                if estado.processar_parcial(ticker, 0.5, preco, ts, motivo=f"recovery_{i}"):
                    e.recovery_feito.append(i)

    def _ajustar_stops(self, estado, ticker, e, preco, minimo_bar, ts):
        # trailing: stop = pico*(1-distancia) apos ganho
        if self.cfg.trailing is not None and preco >= e.entrada * (1 + self.cfg.trailing.ativapor_ganho):
            cand = e.pico * (1 - self.cfg.trailing.distancia)
            e.stop = cand if e.stop is None else max(e.stop, cand)
        # break-even: stop >= entrada*(1+ganho) considerando custos
        if self.cfg.breakeven is not None and preco >= e.entrada * (1 + self.cfg.breakeven.ativapor_ganho):
            be = e.entrada * (1 + (0.005 if self.cfg.breakeven.incluir_custos else 0.0))
            e.stop = be if e.stop is None else max(e.stop, be)
        # aplica stop ao estado (para o motor respeitar no bar seguinte/conservador)
        st = estado.estado.get(ticker)
        if st is not None and e.stop is not None:
            st["stop"] = max(st.get("stop") or -1e18, e.stop)
        # se o minimo do bar violou o stop (conservador: usa minimo), fecha
        if e.stop is not None and minimo_bar is not None and minimo_bar <= e.stop:
            estado.processar(ticker, -1, min(minimo_bar, e.stop) if minimo_bar < e.stop else e.stop,
                            ts, motivo="trailing/breakeven_stop")
