"""Motor de Backtesting (P4/P7)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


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
    lucro_total: float = 0.0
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
        return self.capital_final - self.capital_inicial - self.total_custos


class BacktestEngine:
    """Simulação realista de posições com stops, alvos, custos e slippage."""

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

    def _preco(self, precao: float, compra: bool) -> float:
        return precao * (1 + self.slippage if compra else 1 - self.slippage)

    def _custo(self, quantidade: float, preco: float) -> float:
        bruto = quantidade * preco
        return bruto * (self.taxa_corretagem + self.taxa_emolumentos)

    def executar(  # noqa: C901
        self,
        candles: list[dict[str, Any]],
        sinal: Callable[[dict[str, Any], int], int],
    ) -> BacktestResult:
        """Executa o backtest com uma função de sinal (1=compra, -1=venda, 0=neutro).

        Processa candles em ordem, mantém no máximo uma posição, aplica
        stops/alvos do candle atual e realiza vendas ao fim da série.
        Mantém caixa e patrimônio de forma consistente (nenhuma operação
        cria patrimônio artificialmente).
        """
        resultado = BacktestResult(capital_inicial=self.capital_inicial)
        caixa = self.capital_inicial
        quantidade = 0.0
        preco_entrada = 0.0
        stop: float | None = None
        alvo: float | None = None
        trades: list[Trade] = []
        capital_serie: list[float] = []
        custos_total = 0.0

        def fechar(preco_saida_bruto: float) -> None:
            """Fecha posição atual, atualizando caixa e custos."""
            nonlocal caixa, quantidade, preco_entrada, stop, alvo, custos_total
            preco_saida = self._preco(preco_saida_bruto, compra=False)
            custo_saida = self._custo(quantidade, preco_saida)
            custo_entrada = self._custo(quantidade, preco_entrada)
            custos_total += custo_saida + custo_entrada
            # Paga a compra (já debitado no momento da entrada) e recebe a venda
            caixa += quantidade * preco_saida - custo_saida
            trades.append(
                Trade(
                    entrada=preco_entrada,
                    saida=preco_saida,
                    quantidade=quantidade,
                    custo=custo_saida + custo_entrada,
                    stop=stop,
                    alvo=alvo,
                )
            )
            quantidade = 0.0
            preco_entrada = 0.0
            stop = None
            alvo = None

        for i, candle in enumerate(candles):
            preco = float(candle["fechamento"])
            sinal_atual = int(sinal(candle, i))

            if quantidade > 0:
                # Verifica stop/alvo
                if stop is not None and preco <= stop:
                    fechar(stop)
                elif alvo is not None and preco >= alvo:
                    fechar(alvo)

            if quantidade == 0 and sinal_atual > 0:
                preco_entrada = self._preco(preco, compra=True)
                # Compra 10% do caixa disponível, apenas 1 posição
                capital_disponivel = caixa * 0.10
                quantidade = capital_disponivel / preco_entrada
                custo_entrada = self._custo(quantidade, preco_entrada)
                caixa -= quantidade * preco_entrada + custo_entrada
                custos_total += custo_entrada
                stop = preco_entrada * 0.95
                alvo = preco_entrada * 1.10

            # Marcação a mercado para cálculo de drawdown
            capital_serie.append(caixa + quantidade * preco)

        if quantidade > 0:
            fechar(float(candles[-1]["fechamento"]))

        resultado.trades = trades
        resultado.capital_final = caixa
        resultado.lucro_total = caixa - self.capital_inicial
        resultado.lucro_pct = (resultado.lucro_total / self.capital_inicial) * 100
        resultado.total_custos = custos_total
        resultado.num_operacoes = len(trades)
        resultado.exposicao = sum(t.quantidade * t.saida for t in trades) / (self.capital_inicial * max(len(candles), 1))
        resultado.turnover = sum(t.quantidade * t.entrada for t in trades) / (self.capital_inicial * max(len(candles), 1))
        resultado.periodo_dias = max(len(candles) - 1, 0)

        if trades:
            ganhos = [t for t in trades if (t.saida - t.entrada) * t.quantidade > 0]
            perdas = [t for t in trades if (t.saida - t.entrada) * t.quantidade <= 0]
            resultado.win_rate = (len(ganhos) / len(trades)) * 100
            resultado.taxa_acertos_liquida = resultado.win_rate - (len(perdas) / len(trades)) * 100
            resultado.profit_factor = (
                sum((t.saida - t.entrada) * t.quantidade for t in ganhos)
                / abs(sum((t.saida - t.entrada) * t.quantidade for t in perdas))
                if perdas
                else float("inf")
            )
            resultado.expectancia = resultado.lucro_total / len(trades)
            resultado.payoff = (
                sum((t.saida - t.entrada) * t.quantidade for t in ganhos)
                / abs(sum((t.saida - t.entrada) * t.quantidade for t in perdas))
                if perdas
                else 0.0
            )

        # Drawdown máximo sobre a série de capital
        if capital_serie:
            peak = capital_serie[0]
            max_dd = 0.0
            for cap in capital_serie:
                peak = max(peak, cap)
                if peak > 0:
                    max_dd = max(max_dd, (peak - cap) / peak)
            resultado.max_drawdown = max_dd * 100

        # Retorno bruto (sem custos) e CAGR
        resultado.retorno_bruto_pct = resultado.lucro_pct
        if resultado.periodo_dias > 0 and resultado.capital_inicial > 0:
            anos = resultado.periodo_dias / 365.0
            if anos > 0 and resultado.capital_final > 0:
                resultado.cagr = ((resultado.capital_final / resultado.capital_inicial) ** (1 / anos) - 1) * 100

        # Sharpe/Sortino/Calmar a partir da série de retornos diários
        if len(capital_serie) >= 2:
            retornos = [
                (capital_serie[i] - capital_serie[i - 1]) / capital_serie[i - 1]
                for i in range(1, len(capital_serie))
                if capital_serie[i - 1] > 0
            ]
            if retornos:
                media = sum(retornos) / len(retornos)
                var = sum((r - media) ** 2 for r in retornos) / len(retornos)
                desvio = var ** 0.5
                if desvio > 0:
                    resultado.sharpe = (media / desvio) * (252 ** 0.5)
                # Sortino usa apenas retornos negativos
                neg = [r for r in retornos if r < 0]
                if neg:
                    dd = (sum(r * r for r in neg) / len(neg)) ** 0.5
                    if dd > 0:
                        resultado.sortino = (media / dd) * (252 ** 0.5)
        if resultado.max_drawdown > 0 and resultado.cagr != 0:
            resultado.calmar = resultado.cagr / resultado.max_drawdown

        return resultado


__all__ = ["BacktestEngine", "BacktestResult", "Trade"]
