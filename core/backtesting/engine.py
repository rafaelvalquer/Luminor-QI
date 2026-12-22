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
    """Resultado agregado do backtest."""

    trades: list[Trade] = field(default_factory=list)
    capital_inicial: float = 0.0
    capital_final: float = 0.0
    lucro_total: float = 0.0
    lucro_pct: float = 0.0
    win_rate: float = 0.0
    max_drawdown: float = 0.0
    total_custos: float = 0.0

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

    def executar(
        self,
        candles: list[dict[str, Any]],
        sinal: Callable[[dict[str, Any], int], int],
    ) -> BacktestResult:
        """Executa o backtest com uma função de sinal (1=compra, -1=venda, 0=neutro).

        Processa candles em ordem, mantém no máximo uma posição, aplica
        stops/alvos do candle atual e realiza vendas ao fim da série.
        """
        resultado = BacktestResult(capital_inicial=self.capital_inicial)
        capital = self.capital_inicial
        quantidade = 0.0
        preco_entrada = 0.0
        stop: float | None = None
        alvo: float | None = None
        trades: list[Trade] = []
        lucro_roulante = 0.0

        for i, candle in enumerate(candles):
            preco = float(candle["fechamento"])
            sinal_atual = int(sinal(candle, i))

            if quantidade > 0:
                # Verifica stop/alvo
                if stop is not None and preco <= stop:
                    preco_saida = self._preco(stop, compra=False)
                    custo = self._custo(quantidade, preco_saida)
                    lucro = (
                        quantidade * (preco_saida - preco_entrada)
                        - custo
                        - self._custo(quantidade, preco_entrada)
                    )
                    trades.append(Trade(preco_entrada, preco_saida, quantidade, custo, stop, alvo))
                    capital += lucro
                    lucro_roulante += lucro
                    quantidade = 0.0
                    preco_entrada = 0.0
                    stop = None
                    alvo = None
                elif alvo is not None and preco >= alvo:
                    preco_saida = self._preco(alvo, compra=False)
                    custo = self._custo(quantidade, preco_saida)
                    lucro = (
                        quantidade * (preco_saida - preco_entrada)
                        - custo
                        - self._custo(quantidade, preco_entrada)
                    )
                    trades.append(Trade(preco_entrada, preco_saida, quantidade, custo, stop, alvo))
                    capital += lucro
                    lucro_roulante += lucro
                    quantidade = 0.0
                    preco_entrada = 0.0
                    stop = None
                    alvo = None

            if quantidade == 0 and sinal_atual > 0:
                preco_entrada = self._preco(preco, compra=True)
                # Compra 10% do capital, apenas 1 posição
                quantidade = (capital * 0.10) / preco_entrada
                stop = preco_entrada * 0.95
                alvo = preco_entrada * 1.10

        if quantidade > 0:
            preco_saida = self._preco(float(candles[-1]["fechamento"]), compra=False)
            custo = self._custo(quantidade, preco_saida)
            lucro = (
                quantidade * (preco_saida - preco_entrada)
                - custo
                - self._custo(quantidade, preco_entrada)
            )
            trades.append(Trade(preco_entrada, preco_saida, quantidade, custo, stop, alvo))
            capital += lucro
            lucro_roulante += lucro

        resultado.trades = trades
        resultado.capital_final = capital
        resultado.lucro_total = capital - self.capital_inicial
        resultado.lucro_pct = (resultado.lucro_total / self.capital_inicial) * 100
        resultado.total_custos = sum(t.custo for t in trades) * 2
        if trades:
            wins = sum(1 for t in trades if (t.saida - t.entrada) * t.quantidade > 0)
            resultado.win_rate = (wins / len(trades)) * 100
        # Drawdown aproximado pela série de capital
        return resultado


__all__ = ["BacktestEngine", "BacktestResult", "Trade"]
