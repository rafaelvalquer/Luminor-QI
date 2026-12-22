"""Motor de Backtesting (P4/P7) — delega ao MotorExecucao (fonte única de verdade).

Mantém BacktestResult e Trade para retrocompatibilidade; a execução/contabilidade
é feita exclusivamente por core.execution.MotorExecucao.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from core.execution import ExecucaoConfig, MotorExecucao, ResultadoExecucao


@dataclass
class Trade:
    """Operação simulada."""

    entrada: float
    saida: float
    quantidade: float
    custo: float
    stop: float | None = None
    alvo: float | None = None


@dataclass
class BacktestResult:
    """Resultado agregado do backtest com métricas financeiras."""

    trades: list[Trade] = field(default_factory=list)
    capital_inicial: float = 0.0
    capital_final: float = 0.0
    lucro_total: float = 0.0  # líquido (capital_final - capital_inicial)
    lucro_bruto_total: float = 0.0  # bruto (soma de (saida-entrada)*qtd, sem custos)
    lucro_pct: float = 0.0
    win_rate: float = 0.0
    max_drawdown: float = 0.0
    total_custos: float = 0.0
    # Métricas adicionais (P9.3)
    retorno_bruto_pct: float = 0.0
    cagr: float = 0.0
    sharpe: float = 0.0
    sortino: float = 0.0
    calmar: float = 0.0
    profit_factor: float = 0.0
    expectancia: float = 0.0
    taxa_acertos_liquida: float = 0.0
    payoff: float = 0.0
    exposicao: float = 0.0
    turnover: float = 0.0
    num_operacoes: int = 0
    periodo_dias: int = 0

    @property
    def lucro_bruto(self) -> float:
        """Lucro bruto (sem custos): soma de (saida - entrada) * quantidade."""
        return self.lucro_bruto_total

    @property
    def lucro_liquido(self) -> float:
        """Lucro líquido = capital_final - capital_inicial (= lucro_total)."""
        return self.lucro_total

    @property
    def lucro_bruto_negociado(self) -> float:
        """Lucro bruto operacional = lucro_bruto - total_custos (≈ líquido)."""
        return self.lucro_bruto - self.total_custos


class BacktestEngine:
    """Simulação realista de posições com stops, alvos, custos e slippage.

    V5: toda execução/contabilidade delega a `MotorExecucao` (fonte única de
    verdade). Mantém a API pública (BacktestResult, Trade) para retrocompatível.
    """

    def __init__(
        self,
        capital_inicial: float = 1_000_000.0,
        taxa_corretagem: float = 0.0030,
        taxa_emolumentos: float = 0.0030,
        slippage: float = 0.0010,
    ):
        """Inicializa o motor de backtesting.

        Args:
            capital_inicial: Capital inicial.
            taxa_corretagem: Taxa de corretagem.
            taxa_emolumentos: Taxa de emolumentos.
            slippage: Slippage assumido.

        """
        self.capital_inicial = capital_inicial
        self.taxa_corretagem = taxa_corretagem
        self.taxa_emolumentos = taxa_emolumentos
        self.slippage = slippage

    def _sharpe_serie(self, patrimonio: list[float]) -> float:
        """Sharpe anualizado a partir da série de patrimônio."""
        if len(patrimonio) < 2:
            return 0.0
        rets: list[float] = []
        for i in range(1, len(patrimonio)):
            p_prev = patrimonio[i - 1]
            p_curr = patrimonio[i]
            if p_prev > 0 and p_curr > 0:
                rets.append(p_curr / p_prev - 1.0)
        if len(rets) < 2:
            return 0.0
        n = len(rets)
        media = sum(rets) / n
        var = sum((x - media) ** 2 for x in rets) / n
        desvio = var**0.5
        if desvio <= 0:
            return 0.0
        return float(media / desvio) * float(252**0.5)

    def executar(  # noqa: C901
        self,
        candles: list[dict[str, Any]],
        sinal: Callable[[dict[str, Any], int], int],
        desfase_execucao: int = 1,
    ) -> BacktestResult:
        """Executa o backtest delegando a `MotorExecucao`.

        Converte `candles` (list[dict]) para série OHLC do motor e adapta o
        callback de sinal de `(candle, idx) -> int` para
        `(ticker, ts, close) -> int`. Todo o ledger (caixa, posições, custos,
        stops/alvos, drawdown) é calculado pelo `MotorExecucao`.
        """
        resultado = BacktestResult(capital_inicial=self.capital_inicial)
        if not candles:
            return resultado

        ticker = "ATIVO"
        datas: list[Any] = [c.get("data") for c in candles]
        precos = [float(c["fechamento"]) for c in candles]
        idx_por_ts: dict[Any, int] = {
            d: i for i, d in enumerate(datas) if d is not None
        }

        def sinal_motor(_tk: str, ts: Any, _close: float) -> int:
            i = idx_por_ts.get(ts, -1)
            if i < 0:
                return 0
            return int(sinal({"fechamento": precos[i], "data": datas[i]}, i))

        cfg = ExecucaoConfig(
            capital_inicial=self.capital_inicial,
            taxa_corretagem=self.taxa_corretagem,
            taxa_emolumentos=self.taxa_emolumentos,
            slippage=self.slippage,
            desfase_execucao=desfase_execucao,
            stop_pct=0.05,
            alvo_pct=0.10,
            fator_alocacao=0.10,
        )
        motor = MotorExecucao(cfg)
        series: list[tuple[Any, float]] = list(zip(datas, precos, strict=False))
        res: ResultadoExecucao = motor.executar({ticker: series}, sinal_motor)

        # Reconstrói trades a partir das ordens do motor (compra → venda pareadas)
        ordens = res.ordens
        compras_pendentes: list[Any] = []
        trades: list[Trade] = []
        for o in ordens:
            if o.lado == "compra":
                compras_pendentes.append(o)
            elif o.lado == "venda" and compras_pendentes:
                c = compras_pendentes.pop(0)
                trades.append(
                    Trade(
                        entrada=c.preco_execucao,
                        saida=o.preco_execucao,
                        quantidade=o.quantidade,
                        custo=o.custo,
                    )
                )

        resultado.trades = trades
        resultado.capital_final = res.caixa_final
        resultado.lucro_total = res.caixa_final - self.capital_inicial
        resultado.lucro_pct = (
            (resultado.lucro_total / self.capital_inicial) * 100
            if self.capital_inicial > 0
            else 0.0
        )
        resultado.total_custos = res.custos_total
        resultado.num_operacoes = len(trades)
        resultado.max_drawdown = res.max_drawdown

        # Lucro bruto (soma de (saida - entrada) * qtd sobre trades fechados)
        lucro_bruto_grosso = sum(
            (t.saida - t.entrada) * t.quantidade for t in trades
        )
        resultado.lucro_bruto_total = lucro_bruto_grosso
        resultado.retorno_bruto_pct = (
            (lucro_bruto_grosso / self.capital_inicial) * 100
            if self.capital_inicial > 0
            else 0.0
        )

        # Sharpe a partir da equity curve do motor
        resultado.sharpe = self._sharpe_serie(res.patrimonio_serie)

        # Drawdown já vem do motor (em %)
        # Calmar
        if resultado.max_drawdown > 0 and resultado.cagr != 0:
            resultado.calmar = resultado.cagr / resultado.max_drawdown

        # Duração real / CAGR
        datas_validas = [d for d in datas if d is not None]
        if (
            len(datas_validas) >= 2
            and isinstance(datas_validas[0], date)
            and isinstance(datas_validas[-1], date)
        ):
            resultado.periodo_dias = (datas_validas[-1] - datas_validas[0]).days
        else:
            resultado.periodo_dias = max(len(candles) - 1, 0)

        if (
            resultado.periodo_dias > 0
            and resultado.capital_inicial > 0
            and resultado.capital_final > 0
        ):
            anos = resultado.periodo_dias / 365.0
            if anos > 0:
                resultado.cagr = (
                    (resultado.capital_final / resultado.capital_inicial) ** (1 / anos)
                    - 1
                ) * 100

        # Métricas por trade (base = trades fechados)
        if trades:
            ganhos = [t for t in trades if (t.saida - t.entrada) * t.quantidade > 0]
            perdas = [t for t in trades if (t.saida - t.entrada) * t.quantidade <= 0]
            resultado.win_rate = (len(ganhos) / len(trades)) * 100
            soma_bruto_ganhos = sum(
                (t.saida - t.entrada) * t.quantidade for t in ganhos
            )
            soma_bruto_perdas = abs(
                sum((t.saida - t.entrada) * t.quantidade for t in perdas)
            )
            resultado.profit_factor = (
                soma_bruto_ganhos / soma_bruto_perdas
                if soma_bruto_perdas > 0
                else float("inf")
            )
            ganho_medio = (
                soma_bruto_ganhos / len(ganhos) if ganhos else 0.0
            )
            perda_media_abs = (
                soma_bruto_perdas / len(perdas) if perdas else 0.0
            )
            resultado.payoff = (
                ganho_medio / perda_media_abs if perda_media_abs > 0 else 0.0
            )
            resultado.expectancia = (
                resultado.lucro_total / len(trades)
            )
            vol_total = sum(t.quantidade * t.entrada for t in trades)
            acertos_liquidos = 0
            for t in trades:
                bruto = (t.saida - t.entrada) * t.quantidade
                custo_atribuido = (
                    (resultado.total_custos * (t.quantidade * t.entrada / vol_total))
                    if vol_total
                    else 0.0
                )
                if bruto - custo_atribuido > 0:
                    acertos_liquidos += 1
            resultado.taxa_acertos_liquida = (acertos_liquidos / len(trades)) * 100

        # Exposição e Turnover
        periodo = max(len(candles), 1)
        resultado.exposicao = sum(t.quantidade * t.saida for t in trades) / (
            self.capital_inicial * periodo
        )
        resultado.turnover = sum(t.quantidade * t.entrada for t in trades) / (
            self.capital_inicial * periodo
        )

        return resultado


__all__ = ["BacktestEngine", "BacktestResult", "Trade"]
