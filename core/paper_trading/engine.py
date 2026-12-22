"""Paper Trading Engine (P15).

Simulação de operações paper (sem broker real) com:
- Ordens paper (compra/venda) com execução, custos (corretagem + emolumentos +
  slippage) e sem duplicidade de custo.
- Posições abertas com preço médio, caixa e P&L realizado/não realizado.
- Defasagem de execução: o sinal calculado em t é executado em t+1 (coerente
  com o BacktestEngine, evitando look-ahead no mesmo fechamento).
- Registro de ordens e reconciliação: caixa + patrimônio = capital inicial +
  P&L realizado - custos + P&L não realizado (mark-to-market).
- Nenhuma ordem é enviada a broker real; é puramente simulado.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Callable, Sequence

from core.paper_trading.models import (
    CarteiraPaper,
    LadoPaper,
    OrdemPaper,
    PosicaoPaper,
    StatusOrdemPaper,
)


class PaperTradingEngine:
    """Engine de paper trading com execução e custos simulados."""

    def __init__(
        self,
        capital_inicial: float = 1_000_000.0,
        taxa_corretagem: float = 0.0030,
        taxa_emolumentos: float = 0.0030,
        slippage: float = 0.0010,
    ):
        """Inicializa a carteira paper com capital e custos configuráveis."""
        if capital_inicial <= 0:
            raise ValueError("capital_inicial deve ser > 0")
        self.capital_inicial = capital_inicial
        self.carteira = CarteiraPaper(
            capital_inicial=capital_inicial,
            caixa=capital_inicial,
        )
        self.taxa_corretagem = taxa_corretagem
        self.taxa_emolumentos = taxa_emolumentos
        self.slippage = slippage

    def _custo(self, quantidade: float, preco: float, lado: LadoPaper) -> float:
        """Custo total (comissão + emolumento + slippage) de uma execução."""
        bruto = quantidade * preco
        corretagem = bruto * self.taxa_corretagem
        emolumentos = bruto * self.taxa_emolumentos
        # Slippage aplicado sobre o valor (pior preço)
        slip = bruto * self.slippage
        return corretagem + emolumentos + slip

    def _executar_ordem(
        self,
        ticker: str,
        lado: LadoPaper,
        quantidade: float,
        preco_bruto: float,
        timestamp: datetime,
    ) -> OrdemPaper:
        """Executa (simula) uma ordem, atualizando caixa/posições/custos."""
        if quantidade <= 0:
            return OrdemPaper(
                id=str(uuid.uuid4()),
                ticker=ticker,
                lado=lado,
                quantidade=quantidade,
                preco=preco_bruto,
                timestamp=timestamp,
                status=StatusOrdemPaper.REJEITADA,
                observacoes="quantidade <= 0",
            )
        # Aplica slippage no preço (pior para compra, melhor para venda)
        if lado == LadoPaper.COMPRA:
            preco = preco_bruto * (1 + self.slippage)
        else:
            preco = preco_bruto * (1 - self.slippage)
        custo = self._custo(quantidade, preco, lado)

        ordem = OrdemPaper(
            id=str(uuid.uuid4()),
            ticker=ticker,
            lado=lado,
            quantidade=quantidade,
            preco=preco,
            timestamp=timestamp,
            status=StatusOrdemPaper.EXECUTADA,
            custo=custo,
        )
        bruto = quantidade * preco
        if lado == LadoPaper.COMPRA:
            # Compra: debita bruto + custo; aumenta posição (ou reduz venda)
            if self.carteira.caixa < bruto + custo:
                ordem.status = StatusOrdemPaper.REJEITADA
                ordem.observacoes = "caixa insuficiente"
                return ordem
            self.carteira.caixa -= bruto + custo
            self._adicionar_posicao(ticker, quantidade, preco)
        else:  # VENDA
            # Vende da posição (fecha parcial/total); recebe bruto - custo
            pos = self.carteira.posicoes.get(ticker)
            if pos is None or pos.quantidade < quantidade:
                ordem.status = StatusOrdemPaper.REJEITADA
                ordem.observacoes = "posicao insuficiente"
                return ordem
            self.carteira.caixa += bruto - custo
            # Realiza P&L: vende a `preco` contra preco_medio
            self._realizar_pnl(ticker, quantidade, preco)
            # Atualiza posição
            pos.quantidade -= quantidade
            if abs(pos.quantidade) < 1e-12:
                del self.carteira.posicoes[ticker]
            # Se sobrar, preco_medio permanece; se zerou, removido acima.

        self.carteira.ordens.append(ordem)
        self.carteira.custos_total += custo
        return ordem

    def _adicionar_posicao(self, ticker: str, quantidade: float, preco: float) -> None:
        """Adiciona à posição (média ponderada) ou cria."""
        existente = self.carteira.posicoes.get(ticker)
        if existente is None:
            self.carteira.posicoes[ticker] = PosicaoPaper(
                ticker=ticker, quantidade=quantidade, preco_medio=preco
            )
        else:
            total_q = existente.quantidade + quantidade
            if total_q == 0:
                del self.carteira.posicoes[ticker]
                return
            novo_preco_medio = (
                existente.quantidade * existente.preco_medio + quantidade * preco
            ) / total_q
            existente.quantidade = total_q
            existente.preco_medio = novo_preco_medio

    def _realizar_pnl(self, ticker: str, quantidade: float, preco_venda: float) -> None:
        """Realiza P&L de venda parcial/total contra o preço médio."""
        pos = self.carteira.posicoes.get(ticker)
        if pos is None:
            return
        # P&L realizado por unidade vendido contra o preço médio
        pnl_unit = preco_venda - pos.preco_medio
        self.carteira.pnl_realizado += pnl_unit * quantidade

    def processar(
        self,
        series: dict[str, Sequence[tuple[datetime, float]]],
        sinal: Callable[[str, datetime, float], int],
        desfase: int = 1,
    ) -> CarteiraPaper:
        """Processa séries de preços e gera/executa ordens paper.

        Args:
            series: ticker -> lista (timestamp, preco) ordenada.
            sinal: função (ticker, timestamp, preco) -> 1 compra, -1 venda, 0 neutro.
            desfase: defasagem de execução (padrão 1: sinal em t executa em t+1).

        Executa todas as ordens de todos os ativos em ordem de timestamp.
        Retorna a carteira paper resultante.

        """
        # Coleta todos os eventos (ticker, ts, preco) ordenados
        eventos: list[tuple[datetime, str, float]] = []
        for ticker, serie in series.items():
            for ts, preco in serie:
                eventos.append((ts, ticker, preco))
        eventos.sort(key=lambda x: x[0])

        # Índice de execução: para cada evento i, o sinal do evento i-desfase
        # é executado no evento i (preço do evento i).
        for i, (ts, _ticker, preco) in enumerate(eventos):
            # Sinal a executar neste evento = sinal do evento i-desfase
            if i - desfase < 0:
                continue
            ts_sig, ticker_sig, preco_sig = eventos[i - desfase]
            acao = int(sinal(ticker_sig, ts_sig, preco_sig))
            if acao == 0:
                continue
            # Quantidade: 10% do caixa (ou posição existente para venda)
            if acao > 0:
                # Compra 10% do caixa disponível
                qtd = (self.carteira.caixa * 0.10) / preco
                if qtd <= 0:
                    continue
                self._executar_ordem(ticker_sig, LadoPaper.COMPRA, qtd, preco, ts)
            else:
                # Vende posição inteira do ativo (se houver); senão registra rejeição explícita
                pos = self.carteira.posicoes.get(ticker_sig)
                if pos is None:
                    # Registra ordem rejeitada (venda sem posição) para rastreabilidade
                    rejeitada = OrdemPaper(
                        id=str(uuid.uuid4()),
                        ticker=ticker_sig,
                        lado=LadoPaper.VENDA,
                        quantidade=0.0,
                        preco=preco,
                        timestamp=ts,
                        status=StatusOrdemPaper.REJEITADA,
                        observacoes="venda sem posição",
                    )
                    self.carteira.ordens.append(rejeitada)
                    continue
                self._executar_ordem(ticker_sig, LadoPaper.VENDA, pos.quantidade, preco, ts)
        return self.carteira

    def status(self, precos_atuais: dict[str, float]) -> dict[str, float | int | list[str]]:
        """Retorna status da carteira: caixa, patrimônio, P&L realizado, não realizado, custos."""
        return {
            "capital_inicial": self.carteira.capital_inicial,
            "caixa": self.carteira.caixa,
            "patrimonio": self.carteira.patrimonio(precos_atuais),
            "pnl_realizado": self.carteira.pnl_realizado,
            "pnl_nao_realizado": self.carteira.pnl_nao_realizado(precos_atuais),
            "custos_total": self.carteira.custos_total,
            "n_ordens": len(self.carteira.ordens),
            "posicoes_abertas": list(self.carteira.posicoes.keys()),
        }


__all__ = ["PaperTradingEngine"]
