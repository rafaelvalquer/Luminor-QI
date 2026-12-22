"""Motor de Backtesting (P4/P7)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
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
        desfase_execucao: int = 1,
    ) -> BacktestResult:
        """Executa o backtest com uma função de sinal (1=compra, -1=venda, 0=neutro).

        Processa candles em ordem, mantém no máximo uma posição, aplica
        stops/alvos e realiza vendas ao fim da série.

        Execução temporal: o sinal calculado no candle t é executado no
        candle t + desfase_execucao (padrão 1), evitando execução otimista
        no mesmo fechamento usado para calcular o sinal. Se o sinal for
        executado em t+1, o preço de execução é o fechamento de t+1.

        Contabilidade financeira (sem duplicidade):
        - Custo de entrada é debitado do caixa na compra e contado UMA vez
          em total_custos.
        - Custo de saída é debitado do caixa na venda e contado UMA vez
          em total_custos.
        - total_custos = soma de todos os custos efetivamente debitados.
        - Nenhuma operação cria patrimônio artificialmente.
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
        # Datas dos candles (para duração real / CAGR)
        datas: list[Any] = [c.get("data") for c in candles]

        def _custo_de_entrada(q: float, p: float) -> float:
            return self._custo(q, p)

        def fechar(preco_saida_bruto: float) -> None:
            """Fecha posição atual, atualizando caixa e custos (sem duplicidade)."""
            nonlocal caixa, quantidade, preco_entrada, stop, alvo, custos_total
            preco_saida = self._preco(preco_saida_bruto, compra=False)
            custo_saida = self._custo(quantidade, preco_saida)
            # Custo de entrada já foi debitado e contado na entrada; aqui apenas
            # adicionamos o custo de SAIDA a total_custos e ao caixa.
            custos_total += custo_saida
            # Recebe a venda (já líquido do custo de saída)
            caixa += quantidade * preco_saida - custo_saida
            trades.append(
                Trade(
                    entrada=preco_entrada,
                    saida=preco_saida,
                    quantidade=quantidade,
                    custo=custo_saida,  # custo efetivamente debitado NESTE fechamento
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

            # Sinal do candle i será executado em i + desfase_execucao
            sinal_atual = int(sinal(candle, i))

            # Se há posição, verifica stop/alvo usando o preço atual (t)
            if quantidade > 0:
                # Política conservadora: se stop e alvo ambos alcançados no mesmo
                # candle diário (sem intradiário), assume STOP primeiro.
                # Gap: se o preço ATRAVESSA o stop (preco < stop), vende no
                # preço do candle (gap), não no stop — execução realista.
                if stop is not None and preco <= stop:
                    preco_saida_execucao = preco if preco < stop else stop
                    fechar(preco_saida_execucao)
                elif alvo is not None and preco >= alvo:
                    fechar(alvo)

            # Execução do sinal do candle i - i + desfase_execucao (se >= 1)
            if desfase_execucao > 0:
                idx_execucao = i - desfase_execucao + 1
                if idx_execucao < 0:
                    idx_execucao = 0
                # Sinal a executar no candle atual = sinal calculado em (i - desfase)
                if i - desfase_execucao >= 0:
                    sinal_a_executar = int(
                        sinal(candles[i - desfase_execucao], i - desfase_execucao)
                    )
                else:
                    sinal_a_executar = 0
            else:
                sinal_a_executar = sinal_atual

            # Se acabamos de fechar por stop/alvo, fecha e não reabre neste mesmo candle
            if quantidade == 0:
                # Apenas reabre se houver sinal comprador e ainda não executado neste candle
                # (evita reabrir logo após stop/alvo no mesmo candle)
                pass

            # Lógica de entrada: verifica sinal a executar e posição
            if quantidade == 0 and sinal_a_executar > 0:
                preco_entrada = self._preco(preco, compra=True)
                capital_disponivel = caixa * 0.10
                quantidade = capital_disponivel / preco_entrada
                custo_entrada = self._custo(quantidade, preco_entrada)
                caixa -= quantidade * preco_entrada + custo_entrada
                custos_total += custo_entrada  # contado UMA vez
                stop = preco_entrada * 0.95
                alvo = preco_entrada * 1.10

            # Marcação a mercado para cálculo de drawdown (capital = caixa + posição*)
            capital_serie.append(caixa + quantidade * preco)

        # Liquidação final ao fim da série
        if quantidade > 0:
            fechar(float(candles[-1]["fechamento"]))

        resultado.trades = trades
        resultado.capital_final = caixa
        resultado.lucro_total = caixa - self.capital_inicial
        resultado.lucro_pct = (resultado.lucro_total / self.capital_inicial) * 100
        resultado.total_custos = custos_total
        resultado.num_operacoes = len(trades)

        # Reconciliação contábil:
        # lucro_bruto_total = soma de (saida-entrada)*qtd sobre trades fechados
        # Reconciliação: capital_final = capital_inicial + lucro_bruto_total - total_custos
        lucro_bruto_grosso = sum(t.saida * t.quantidade - t.entrada * t.quantidade for t in trades)
        resultado.lucro_bruto_total = lucro_bruto_grosso
        resultado.retorno_bruto_pct = (lucro_bruto_grosso / self.capital_inicial) * 100

        # Exposição e Turnover (base = capital_inicial * periodo)
        periodo = max(len(candles), 1)
        resultado.exposicao = sum(t.quantidade * t.saida for t in trades) / (
            self.capital_inicial * periodo
        )
        resultado.turnover = sum(t.quantidade * t.entrada for t in trades) / (
            self.capital_inicial * periodo
        )

        # Duração real (dias corridos) quando datas disponíveis; senão n-1
        datas_validas = [d for d in datas if d is not None]
        if (
            len(datas_validas) >= 2
            and isinstance(datas_validas[0], date)
            and isinstance(datas_validas[-1], date)
        ):
            resultado.periodo_dias = (datas_validas[-1] - datas_validas[0]).days
        else:
            resultado.periodo_dias = max(len(candles) - 1, 0)

        # Métricas de operação (base = trades fechados)
        if trades:
            # Resultado por trade após custos: ganho = (saida - entrada)*qtd - custo_total_trade
            # O custo de cada trade no Trade é o custo de saída; o custo de entrada foi
            # debitado na entrada. Para métricas líquidas, usamos lucro líquido por trade:
            # entrada_bruto = entrada*qtd; saida_bruta = saida*qtd; custo_total_trade =
            # custo_entrada + custo_saida. Reconstruímos o custo de entrada via total_custos
            # proporcional? Simplificamos: ganho líquido por trade = (saida-entrada)*qtd -
            # custo_saida - custo_entrada_implied. Como não guardamos custo_entrada no Trade,
            # usamos a receita bruta e deduzimos custos proporcionalmente ao volume para
            # não duplicar. Para precisão, calculamos lucro líquido global via caixa e
            # métricas por trade via resultado bruto (bruto).
            ganhos = [t for t in trades if (t.saida - t.entrada) * t.quantidade > 0]
            perdas = [t for t in trades if (t.saida - t.entrada) * t.quantidade <= 0]
            resultado.win_rate = (len(ganhos) / len(trades)) * 100
            # Taxa de acertos líquida: proporção de operações com resultado positivo
            # após custos. Como o Trade guarda custo (saida) e não entrada, usamos
            # lucro bruto por trade e deduzimos custos totais de forma proporcional.
            soma_bruto_ganhos = sum((t.saida - t.entrada) * t.quantidade for t in ganhos)
            soma_bruto_perdas = abs(sum((t.saida - t.entrada) * t.quantidade for t in perdas))
            # Profit Factor: ganhos totais / perdas totais absolutas (bruto, por definição)
            resultado.profit_factor = (
                soma_bruto_ganhos / soma_bruto_perdas if soma_bruto_perdas > 0 else float("inf")
            )
            # Payoff: ganho médio / perda média absoluta (por trade, bruto)
            ganho_medio = soma_bruto_ganhos / len(ganhos) if ganhos else 0.0
            perda_media_abs = soma_bruto_perdas / len(perdas) if perdas else 0.0
            resultado.payoff = ganho_medio / perda_media_abs if perda_media_abs > 0 else 0.0
            # Expectância: lucro líquido médio por operação (lucro_total / num)
            resultado.expectancia = resultado.lucro_total / len(trades)
            # Taxa de acertos líquida aproximada: proporção de ganhos brutos após
            # dedução de custos totais — usamos (lucro_total > 0 por trade) proxy.
            # Para rigor, lucro líquido por trade = bruto - custo_atribuido; atribuímos
            # custos totais proporcionalmente ao volume de cada trade.
            vol_total = sum(t.quantidade * t.entrada for t in trades) if trades else 0.0
            acertos_liquidos = 0
            for t in trades:
                bruto = (t.saida - t.entrada) * t.quantidade
                custo_atribuido = (
                    (custos_total * (t.quantidade * t.entrada / vol_total)) if vol_total else 0.0
                )
                if bruto - custo_atribuido > 0:
                    acertos_liquidos += 1
            resultado.taxa_acertos_liquida = (acertos_liquidos / len(trades)) * 100

        # Drawdown máximo sobre a série COMPLETA de patrimônio (inclui capital inicial)
        if capital_serie:
            # inclui capital_inicial como primeiro ponto para capturar drawdown inicial
            serie_completa = [self.capital_inicial] + capital_serie
            peak = serie_completa[0]
            max_dd = 0.0
            for cap in serie_completa:
                peak = max(peak, cap)
                if peak > 0:
                    max_dd = max(max_dd, (peak - cap) / peak)
            resultado.max_drawdown = max_dd * 100

        # CAGR com duração real (dias corridos)
        if (
            resultado.periodo_dias > 0
            and resultado.capital_inicial > 0
            and resultado.capital_final > 0
        ):
            anos = resultado.periodo_dias / 365.0
            if anos > 0:
                resultado.cagr = (
                    (resultado.capital_final / resultado.capital_inicial) ** (1 / anos) - 1
                ) * 100

        # Sharpe/Sortino/Calmar a partir da série de retornos diários (capital_serie)
        if len(capital_serie) >= 2:
            retornos = [
                (capital_serie[i] - capital_serie[i - 1]) / capital_serie[i - 1]
                for i in range(1, len(capital_serie))
                if capital_serie[i - 1] > 0
            ]
            if retornos:
                media = sum(retornos) / len(retornos)
                var = sum((r - media) ** 2 for r in retornos) / len(retornos)
                desvio = var**0.5
                if desvio > 0:
                    resultado.sharpe = (media / desvio) * (252**0.5)
                neg = [r for r in retornos if r < 0]
                if neg:
                    dd = (sum(r * r for r in neg) / len(neg)) ** 0.5
                    if dd > 0:
                        resultado.sortino = (media / dd) * (252**0.5)
        if resultado.max_drawdown > 0 and resultado.cagr != 0:
            resultado.calmar = resultado.cagr / resultado.max_drawdown

        return resultado


__all__ = ["BacktestEngine", "BacktestResult", "Trade"]
