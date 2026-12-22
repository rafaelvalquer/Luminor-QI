"""Motor de execução e contabilidade compartilhado (V5).

Unifica execução e contabilidade para Backtest, Strategy Discovery, Especialização
e Paper Trading. Princípios:

- Execução POR ATIVO: o sinal de um ativo usa o preço **do próprio ativo**
  (nunca preço de outro ativo), com defasagem por série (por evento/índice).
- Custo/slippage aplicados UMA vez por execução (entrada e saída).
- Stops/alvos com gap: se o preço atravessa o nível, executa no preço do evento
  (gap realista), não no nível ideal.
- Mark-to-market e drawdown sobre a série de patrimônio (inclui capital inicial).
- Reconciliação: soma dos custos das ordens == custos_total; sem ordens inválidas;
  patrimônio finito/positivo.
- Nunca cria patrimônio artificial nem usa preço "fantasma".
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence

from core.execution.models import PosicaoPaper


@dataclass
class ExecucaoConfig:
    """Parâmetros compartilhados de execução/custos."""

    capital_inicial: float = 1_000_000.0
    taxa_corretagem: float = 0.0030  # 0,3%
    taxa_emolumentos: float = 0.0030  # 0,3%
    slippage: float = 0.0010  # 0,1% por lado
    fator_alocacao: float = 0.10  # fração do caixa por compra
    stop_pct: float = 0.05  # stop a 5% abaixo da entrada (0 = desliga)
    alvo_pct: float = 0.10  # alvo a 10% acima da entrada (0 = desliga)
    limite_liquidez: float | None = None  # max ações por execução; None = sem limite
    desfase_execucao: int = 1  # sinal no evento i executa no evento i+desfase (por ativo)


@dataclass
class OrdemExecucao:
    """Ordem executada pelo motor."""

    ticker: str
    lado: str  # "compra" | "venda"
    quantidade: float
    preco_bruto: float
    preco_execucao: float  # já com slippage
    custo: float  # corretagem+emolumentos (slippage está no preço)
    timestamp: object
    observacoes: str = ""


@dataclass
class ResultadoExecucao:
    """Resultado de uma execução com reconciliação."""

    capital_inicial: float
    caixa_final: float
    posicoes: dict[str, PosicaoPaper]
    ordens: list[OrdemExecucao] = field(default_factory=list)
    custos_total: float = 0.0
    patrimonio_final: float = 0.0
    max_drawdown: float = 0.0
    reconciliado: bool = False
    alertas: list[str] = field(default_factory=list)
    rejeitadas: list[OrdemExecucao] = field(default_factory=list)


class _Estado:
    """Estado mutável da execução (caixa, posições, custos, ordens)."""

    def __init__(self, cfg: ExecucaoConfig) -> None:
        self._cfg = cfg
        self.caixa = cfg.capital_inicial
        self.posicoes: dict[str, PosicaoPaper] = {}
        self.ordens: list[OrdemExecucao] = []
        self.custos_total = 0.0
        self.alertas: list[str] = []
        self.rejeitadas: list[OrdemExecucao] = []
        self.estado: dict[str, dict[str, Any]] = {}  # por ticker: qtd, entrada, stop, alvo

    def _preco(self, bruto: float, compra: bool) -> float:
        return bruto * (1 + self._cfg.slippage if compra else 1 - self._cfg.slippage)

    def _custo(self, quantidade: float, preco: float) -> float:
        return quantidade * preco * (self._cfg.taxa_corretagem + self._cfg.taxa_emolumentos)

    def processar(self, ticker: str, acao: int, preco: float, ts: object) -> None:
        """Executa uma ação (1 compra, -1 venda) no preço do próprio ativo."""
        cfg = self._cfg
        st = self.estado.setdefault(
            ticker, {"qtd": 0.0, "entrada": 0.0, "stop": None, "alvo": None}
        )
        if acao > 0:
            if st["qtd"] > 0:
                return  # uma posição por ativo
            preco_e = self._preco(preco, compra=True)
            alocado = self.caixa * cfg.fator_alocacao
            qtd = alocado / preco_e
            if cfg.limite_liquidez is not None:
                qtd = min(qtd, cfg.limite_liquidez)
            if qtd <= 0:
                return
            custo = self._custo(qtd, preco_e)
            self.caixa -= qtd * preco_e + custo
            self.custos_total += custo
            st["qtd"] = qtd
            st["entrada"] = preco_e
            st["stop"] = preco_e * (1 - cfg.stop_pct) if cfg.stop_pct > 0 else None
            st["alvo"] = preco_e * (1 + cfg.alvo_pct) if cfg.alvo_pct > 0 else None
            self.posicoes[ticker] = PosicaoPaper(
                ticker=ticker, quantidade=qtd, preco_medio=preco_e
            )
            self.ordens.append(
                OrdemExecucao(ticker, "compra", qtd, preco, preco_e, custo, ts)
            )
        else:
            if st["qtd"] <= 0:
                self.alertas.append(f"venda_sem_posicao:{ticker}:{ts}")
                self.rejeitadas.append(
                    OrdemExecucao(
                        ticker, "venda", 0.0, preco, preco, 0.0, ts,
                        observacoes="venda sem posição",
                    )
                )
                return
            preco_e = self._preco(preco, compra=False)
            qtd = st["qtd"]
            custo = self._custo(qtd, preco_e)
            self.caixa += qtd * preco_e - custo
            self.custos_total += custo
            st["qtd"] = 0.0
            st["entrada"] = 0.0
            st["stop"] = None
            st["alvo"] = None
            self.posicoes.pop(ticker, None)
            self.ordens.append(
                OrdemExecucao(ticker, "venda", qtd, preco, preco_e, custo, ts)
            )

    def verificar_stop_alvo(self, ticker: str, preco: float, ts: object) -> None:
        """Fecha posição se stop/alvo é tocado (gap: executa no preço do evento)."""
        st = self.estado.get(ticker)
        if st is None or st["qtd"] <= 0:
            return
        if st["stop"] is not None and preco <= st["stop"]:
            self.processar(ticker, -1, preco, ts)
        elif st["alvo"] is not None and preco >= st["alvo"]:
            self.processar(ticker, -1, preco, ts)


def _reconciliou(
    caixa_final: float,
    posicoes: dict[str, PosicaoPaper],
    precos_finais: dict[str, float],
    custos_total: float,
    ordens: list[OrdemExecucao],
) -> bool:
    """Consistência contábil básica (sem patrimônio artificial)."""
    if any(o.quantidade <= 0 for o in ordens):
        return False
    if any(o.custo < -1e-9 for o in ordens):
        return False
    if abs(sum(o.custo for o in ordens) - custos_total) > 1e-6:
        return False
    pat = caixa_final + sum(
        p.quantidade * precos_finais.get(t, p.preco_medio) for t, p in posicoes.items()
    )
    if not math.isfinite(pat) or pat <= 0:
        return False
    return True


class MotorExecucao:
    """Executa séries multiativo com contabilidade compartilhada."""

    def __init__(self, config: ExecucaoConfig | None = None) -> None:
        """Inicializa o motor com a configuração de execução/custos."""
        self.cfg = config or ExecucaoConfig()

    def executar(  # noqa: C901
        self,
        series: dict[str, Sequence[tuple[object, float]]],
        sinal: Callable[[str, object, float], int],
    ) -> ResultadoExecucao:
        cfg = self.cfg
        estado = _Estado(cfg)

        # Histórico por ativo ordenado por timestamp (date ou datetime).
        # Execução por ativo: sinal do evento i-desfase executa no evento i do
        # MESMO ativo, com o preço do próprio evento i (nunca outro ativo).
        hist: dict[str, list[tuple[object, float]]] = {
            t: sorted(series[t], key=lambda x: x[0])  # type: ignore[arg-type,return-value]
            for t in series
        }
        todos_ts: list[Any] = sorted({ts for t in hist for ts, _ in hist[t]})
        preco_atual: dict[str, float] = {}
        patrimonio_serie: list[float] = [cfg.capital_inicial]

        def patrimonio(precos: dict[str, float]) -> float:
            tot = estado.caixa
            for ticker, pos in estado.posicoes.items():
                p = precos.get(ticker, pos.preco_medio)
                tot += pos.quantidade * p
            return tot

        for ts in todos_ts:
            precos_ts: dict[str, float] = {}
            for ticker, serie in hist.items():
                for dd, p in serie:
                    if dd == ts:
                        precos_ts[ticker] = p
                        preco_atual[ticker] = p
                        break
            # Para cada ativo com evento em ts: stop/alvo (gap) e sinal defasado
            for ticker in hist:
                if ticker not in precos_ts:
                    continue
                serie = hist[ticker]
                idx_hoje = next(i for i, (dd, _) in enumerate(serie) if dd == ts)
                preco = precos_ts[ticker]
                estado.verificar_stop_alvo(ticker, preco, ts)
                idx_sinal_exec = idx_hoje - cfg.desfase_execucao
                if idx_sinal_exec < 0:
                    continue
                d_sig, p_sig = serie[idx_sinal_exec]
                acao = int(sinal(ticker, d_sig, p_sig))
                if acao == 0:
                    continue
                estado.processar(ticker, acao, preco, ts)
            patrimonio_serie.append(patrimonio(preco_atual))

        # Liquida posições finais no último preço de cada ativo
        if todos_ts:
            ultimo = todos_ts[-1]
            for ticker in list(estado.posicoes.keys()):
                preco = hist[ticker][-1][1]
                estado.processar(ticker, -1, preco, ultimo)

        caixa_final = estado.caixa
        patrimonio_final = patrimonio(preco_atual)
        resultado = ResultadoExecucao(
            capital_inicial=cfg.capital_inicial,
            caixa_final=caixa_final,
            posicoes=estado.posicoes,
            ordens=estado.ordens,
            custos_total=estado.custos_total,
            patrimonio_final=patrimonio_final,
            alertas=estado.alertas,
            rejeitadas=estado.rejeitadas,
        )
        if len(patrimonio_serie) >= 2:
            peak = patrimonio_serie[0]
            max_dd = 0.0
            for p in patrimonio_serie:
                peak = max(peak, p)
                if peak > 0:
                    max_dd = max(max_dd, (peak - p) / peak)
            resultado.max_drawdown = max_dd * 100
        resultado.reconciliado = _reconciliou(
            caixa_final,
            estado.posicoes,
            preco_atual,
            estado.custos_total,
            estado.ordens,
        )
        return resultado


__all__ = ["ExecucaoConfig", "OrdemExecucao", "ResultadoExecucao", "MotorExecucao"]
