"""Testes independentes de contabilidade e execução do BacktestEngine (P0/A6).

Cenários com resultados calculados manualmente, incluindo reconciliação
contábil e ausência de duplicidade de custo. Nenhuma operação cria
patrimônio artificialmente.
"""

from datetime import date, timedelta

from core.backtesting.engine import BacktestEngine


def _candle(i: int, fechamento: float, data: date | None = None) -> dict:
    return {
        "ticker": "ITUB4",
        "data": data or date(2024, 1, 2) + timedelta(days=i),
        "fechamento": fechamento,
        "abertura": fechamento,
        "maxima": fechamento,
        "minima": fechamento,
        "volume": 1000,
        "volume_financeiro": fechamento * 1000,
    }


def _candles_precos(precos: list[float]) -> list[dict]:
    return [_candle(i, p) for i, p in enumerate(precos)]


def test_sem_custos_compra_venda_ganho_conhecido():
    """Compra em t+1 (defasagem=1) e saída por alvo automático (1.1x).

    candles: [10(sinal comprar), 12(execução compra, alvo=13.2), 13.2(alvo atingido, execução no gap)]
    Compra em 12, alvo = 12*1.1 = 13.2. No candle 13.2 (preco 13.2 >= 13.2) fecha por alvo no preço de abertura (gap execution).
    qty = 100_000/12. Ganho = (13.2-12)*qty.
    """
    candles = _candles_precos([10.0, 12.0, 13.2])

    def sinal(c, _i):
        if c["fechamento"] == 10.0:
            return 1
        return 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0
    )
    r = engine.executar(candles, sinal)
    qty = 100_000 / 12.0  # compra executada a 12
    alvo = 12.0 * 1.10
    ganho_esperado = (alvo - 12.0) * qty
    assert abs(r.lucro_total - ganho_esperado) < 1e-6
    assert r.total_custos == 0.0
    # Reconciliação: capital_final = capital_inicial + bruto - custos
    assert abs(r.capital_final - (1_000_000 + ganho_esperado - 0)) < 1e-6
    assert abs(r.lucro_bruto - ganho_esperado) < 1e-6
    assert abs(r.lucro_total - ganho_esperado) < 1e-6


def test_sem_custos_perda_conhecida():
    """Perda com defasagem=1: compra a 12, queda para 10, liquida a 10 (sem alvo)."""
    # candles: [10(sinal comprar), 12(execução compra, alvo=13.2), 10(queda, abaixo do stop? stop=11.4 → 10<11.4 => stop)]
    # Para evitar alvo/stop antes da queda desejada, preço deve ficar entre 11.4 e 13.2 até o fim.
    # Usamos: [10, 12, 13, 10] — 13 está entre stop(11.4) e alvo(13.2), sem tocar; 10 < stop => stop gap.
    candles = _candles_precos([10.0, 12.0, 13.0, 10.0])

    def sinal(c, _i):
        if c["fechamento"] == 10.0:
            return 1
        return 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0
    )
    r = engine.executar(candles, sinal)
    qty = 100_000 / 12.0  # compra a 12, stop = 11.4
    # No preço 10 (gap abaixo do stop 11.4), vende no gap 10.
    perda_esperada = (10.0 - 12.0) * qty  # negativa
    assert abs(r.lucro_total - perda_esperada) < 1e-6
    assert r.total_custos == 0.0
    assert abs(r.lucro_bruto - perda_esperada) < 1e-6
    assert r.profit_factor == 0.0 or r.profit_factor == float("inf")


def test_com_custos_sem_duplicidade():
    """Custo de entrada e saída contado uma vez cada; total_custos = soma real.

    Preço constante 10, custo por trade = taxa. Compra e venda sem prejuízo
    bruto, mas lucro líquido negativo = custos. Verifica que total_custos
    NÃO é dobrado (antes: entrada contada 2x).
    """
    candles = _candles_precos([10.0, 10.0, 10.0])

    def sinal(c, _i):
        if c["fechamento"] == 10.0:
            return 1
        return 0

    taxa = 0.001  # 0,1%
    engine = BacktestEngine(
        capital_inicial=1_000_000.0,
        taxa_corretagem=taxa,
        taxa_emolumentos=0.0,
        slippage=0.0,
    )
    r = engine.executar(candles, sinal)
    qty = 100_000 / 10.0
    custo_entrada = qty * 10.0 * taxa  # = 100_000 * 0.001
    custo_saida = qty * 10.0 * taxa
    # Custo de saída é debitado na venda/fechamento final
    # total_custos deve ser custo_entrada + custo_saida (UMA vez cada)
    assert abs(r.total_custos - (custo_entrada + custo_saida)) < 1e-6
    # Lucro bruto = 0 (preço constante); lucro líquido = -total_custos
    assert abs(r.lucro_bruto) < 1e-6
    assert abs(r.lucro_total + r.total_custos) < 1e-6
    # Reconciliação estrita
    assert abs(r.capital_final - (1_000_000 + r.lucro_bruto - r.total_custos)) < 1e-6


def test_carteira_sem_operacoes():
    """Sem sinais: lucro zero, sem custos, sem trades."""
    candles = _candles_precos([10.0, 11.0, 12.0])
    engine = BacktestEngine(capital_inicial=1_000_000.0)
    r = engine.executar(candles, lambda _c, _i: 0)
    assert r.num_operacoes == 0
    assert r.lucro_total == 0.0
    assert r.total_custos == 0.0
    assert r.capital_final == 1_000_000.0
    assert r.max_drawdown == 0.0


def test_max_drawdown_inclui_capital_inicial_e_liquidacao():
    """MDD considera série completa (capital inicial e liquidação final).

    Posição comprada e sofre queda significativa antes de recuperar.
    candles: [50(compra sinal), 100(execução), 50(queda -100% da entrada), 200(recover)]
    Compra em 100 (qty=1000). Queda para 50 → -50% no patrimônio da posição.
    """
    candles = _candles_precos([50.0, 100.0, 50.0, 200.0])

    def sinal(c, _i):
        return 1 if c["fechamento"] == 50.0 else 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0
    )
    r = engine.executar(candles, sinal)
    assert r.max_drawdown > 0
    assert r.max_drawdown <= 100.0


def test_stop_com_gap():
    """Stop acionado com gap (preço cai abaixo do stop) vende no preço do gap.

    candles: [50(sinal comprar), 100(execução compra, stop=95), 90(gap)]
    Compra em 100, stop=95. No candle 90, preco <= stop → fecha em 90 (gap).
    Lucro = (90-100)*qty.
    """
    candles = _candles_precos([50.0, 100.0, 90.0])

    def sinal(c, _i):
        return 1 if c["fechamento"] == 50.0 else 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0
    )
    r = engine.executar(candles, sinal)
    qty = 100_000 / 100.0  # 1000
    lucro_esperado = (90.0 - 100.0) * qty  # -10_000 (stop gap)
    assert abs(r.lucro_total - lucro_esperado) < 1e-6


def test_execucao_defasada_nao_usa_mesmo_fechamento():
    """Sinal em t NÃO executa em t; executa em t+1 (sem look-ahead).

    Se o sinal comprar só quando o preço já sobe para 20, a execução deve
    ocorrer no preço de t+1. Com desfase=1, não compra ao preço 20 de t.
    """
    # Candle 0: preco 10 (sinal comprar), candle 1: preco 20 (sinal vender).
    # Com desfase=1: compra usa preço de t+1 = 20? Não — compra sinal de t=0
    # executa em t=1 no preço 20. Isso é o correto: não compra em 10.
    candles = _candles_precos([10.0, 20.0])

    def sinal(c, _i):
        if c["fechamento"] == 10.0:
            return 1
        return 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0
    )
    # Sem desfase (padrão 1): compra no preço 20 (t+1), não em 10.
    r = engine.executar(candles, sinal)
    qty = 100_000 / 20.0  # 5000
    # Vende no fim (último preço 20) sem lucro bruto; posição comprada e liquidada a 20.
    lucro_bruto_esperado = (20.0 - 20.0) * qty  # 0 (comprou e liquidou a 20)
    assert abs(r.lucro_bruto - lucro_bruto_esperado) < 1e-6


def test_reconciliacao_contabil_geral():
    """Reconciliação: capital_final = capital_inicial + bruto - custos (sempre)."""
    candles = _candles_precos([10.0, 13.0, 11.0, 15.0])

    def sinal(c, _i):
        if c["fechamento"] == 10.0:
            return 1
        if c["fechamento"] == 15.0:
            return -1
        return 0

    engine = BacktestEngine(
        capital_inicial=1_000_000.0, taxa_corretagem=0.002, taxa_emolumentos=0.001, slippage=0.001
    )
    r = engine.executar(candles, sinal)
    # Reconciliação estrita em qualquer cenário:
    assert abs(r.capital_final - (r.capital_inicial + r.lucro_bruto - r.total_custos)) < 1e-6
    # total_custos > 0 quando há custos
    assert r.total_custos > 0
    # Nenhum trade tem patrimônio artificial: lucro bruto é soma de trades
    assert (
        abs(
            r.lucro_bruto - sum(t.saida * t.quantidade - t.entrada * t.quantidade for t in r.trades)
        )
        < 1e-6
    )
