"""Testes do Paper Trading Engine (P15)."""

from datetime import datetime, timedelta

from core.paper_trading import (
    LadoPaper,
    PaperTradingEngine,
    StatusOrdemPaper,
)


def _serie(subindo: bool = True, n: int = 20, inicio: datetime | None = None):
    inicio = inicio or datetime(2024, 1, 1, 10, 0)
    precos = [100 + i * 1.0 for i in range(n)] if subindo else [200 - i * 1.0 for i in range(n)]
    return [(inicio + timedelta(hours=i), p) for i, p in enumerate(precos)]


def _sinal_simple(ticker: str, ts: datetime, preco: float) -> int:
    # Compra sempre no primeiro evento, vende quando precao > 110 (subindo)
    return 1 if preco <= 101 else (-1 if preco >= 110 else 0)


def test_carteira_inicial():
    engine = PaperTradingEngine(capital_inicial=1_000_000.0)
    st = engine.status({})
    assert st["caixa"] == 1_000_000.0
    assert st["patrimonio"] == 1_000_000.0
    assert st["pnl_realizado"] == 0.0
    assert st["custos_total"] == 0.0


def test_compra_e_venda_paper_com_custos():
    engine = PaperTradingEngine(
        capital_inicial=1_000_000.0,
        taxa_corretagem=0.001,
        taxa_emolumentos=0.0,
        slippage=0.0,
    )
    serie = _serie(subindo=True, n=30)
    carteira = engine.processar({"A": serie}, _sinal_simple, desfase=1)
    # Deve haver ao menos uma compra e uma venda executadas
    executas = [o for o in carteira.ordens if o.status == StatusOrdemPaper.EXECUTADA]
    compras = [o for o in executas if o.lado == LadoPaper.COMPRA]
    vendas = [o for o in executas if o.lado == LadoPaper.VENDA]
    assert compras, "deveria haver ao menos uma compra executada"
    assert vendas, "deveria haver ao menos uma venda executada"
    # Custos > 0 (corretagem) e não duplicados: custos_total = soma dos custos das ordens
    assert carteira.custos_total > 0
    assert abs(carteira.custos_total - sum(o.custo for o in carteira.ordens)) < 1e-6


def test_defasagem_executa_em_t_mais_um():
    """Sinal em t não executa em t; verifica que a primeira compra ocorre em t+1."""
    engine = PaperTradingEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0, taxa_emolumentos=0, slippage=0
    )
    # Série que começa subindo; sinal compra quando preco <= 101
    serie = _serie(subindo=True, n=10)
    # Primeiro preco = 100 (compra sinal), execução deve ser no segundo evento (101)
    engine.processar({"A": serie}, _sinal_simple, desfase=1)
    compras = [o for o in engine.carteira.ordens if o.lado == LadoPaper.COMPRA]
    assert compras, "deveria haver ao menos uma compra"
    # O preço de execução da primeira compra deve ser o do segundo evento (101), não o do primeiro (100)
    # (com desfase=1, sinal do evento 0 executa no evento 1)
    assert compras[0].preco >= 101.0 - 1e-9


def test_rejeita_venda_sem_posicao():
    engine = PaperTradingEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0, taxa_emolumentos=0, slippage=0
    )

    # Sinal só vende, mas sem posição → rejeitada
    def vende_sempre(_t, _ts, _p):
        return -1

    serie = _serie(subindo=True, n=10)
    carteira = engine.processar({"A": serie}, vende_sempre, desfase=1)
    # Pode haver ordens venda rejeitadas (sem posição)
    assert any(o.status == StatusOrdemPaper.REJEITADA for o in carteira.ordens)


def test_pnl_nao_realizado_mark_to_market():
    engine = PaperTradingEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0, taxa_emolumentos=0, slippage=0
    )
    serie = _serie(subindo=True, n=30)
    engine.processar({"A": serie}, _sinal_simple, desfase=1)
    # Preço atual maior que o de compra → P&L não realizado >= 0 se posição aberta
    precos_atuais = {"A": 200.0}
    st = engine.status(precos_atuais)
    # Pode ou não ter posição aberta; se tiver, nao_realizado > 0
    if st["posicoes_abertas"]:
        assert st["pnl_nao_realizado"] > 0


def test_patrimonio_correto_com_posicao_aberta():
    """Patrimônio = caixa + Σ(qtd * preço_mercado), sem perder a base da posição.

    Regressão: antes era caixa + variação (perdia o custo de aquisição).
    """
    engine = PaperTradingEngine(capital_inicial=1_000_000.0, taxa_corretagem=0, taxa_emolumentos=0, slippage=0)
    # Compra 10% do caixa a 100 (10.000 ações, caixa cai 1.000.000*... fator 0.10 -> 100.000)
    serie = _serie(subindo=True, n=5)
    carteira = engine.processar({"A": serie}, _sinal_simple, desfase=1)
    if carteira.posicoes:
        pos = list(carteira.posicoes.values())[0]
        preco_atual = pos.preco_medio * 1.5
        st = engine.status({"A": preco_atual})
        # patrimonio deve ser caixa + qtd*preco_atual (aproximadamente), não caixa+variacao
        esperado = st["caixa"] + pos.quantidade * preco_atual
        assert abs(st["patrimonio"] - esperado) < 1e-6
        # E deve ser maior que caixa + variacao simples (que subestimava)
        assert st["patrimonio"] > st["caixa"] + (preco_atual - pos.preco_medio) * pos.quantidade + 1


def test_reconciliacao_caixa_patrimonio():
    """Patrimonio = caixa + pnl_nao_realizado; patrimonio coerente com caixa e posições."""
    engine = PaperTradingEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.001, taxa_emolumentos=0.001, slippage=0.001
    )
    serie = _serie(subindo=True, n=25)
    engine.processar({"A": serie}, _sinal_simple, desfase=1)
    st = engine.status({"A": 150.0})
    # Patrimônio = caixa + não realizado (definição do engine)
    assert abs(st["patrimonio"] - (st["caixa"] + st["pnl_nao_realizado"])) < 1e-6
    # Caixa nunca negativo (compras só com caixa suficiente)
    assert st["caixa"] >= -1e-6


def test_sem_ordens_com_sinal_zero():
    engine = PaperTradingEngine(capital_inicial=1_000_000.0)
    serie = _serie(subindo=True, n=10)
    carteira = engine.processar({"A": serie}, lambda _t, _ts, _p: 0, desfase=1)
    assert len(carteira.ordens) == 0
    assert carteira.caixa == 1_000_000.0
