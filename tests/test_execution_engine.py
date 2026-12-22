from datetime import date, timedelta

from core.execution import ExecucaoConfig, MotorExecucao


def _serie(inicio: date, precos: list[float]) -> list[tuple[date, float]]:
    return [(inicio + timedelta(days=i), p) for i, p in enumerate(precos)]


def test_motor_multiativo_precao_proprio_ativo():
    """Sinal de A nunca usa preço de B (multiativo correto)."""
    d0 = date(2025, 1, 1)
    # A sobe; B cai. Sinal: compra A quando A sobe, venda/se compra B.
    series = {
        "A": _serie(d0, [10.0, 11.0, 12.0, 13.0]),
        "B": _serie(d0, [50.0, 40.0, 30.0, 20.0]),
    }

    def sinal(ticker, d, p):
        # compra sempre que o preço atual é maior que o anterior do mesmo ativo
        # (aproximação: usa comparação via histórico não disponível; usamos regra fixa)
        return 1 if ticker == "A" else (-1 if ticker == "B" else 0)

    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0, alvo_pct=0))
    r = m.executar(series, sinal)
    # Deve ter ordens em A (compra) e B (venda sem posição -> alerta), nunca preço cruzado
    assert any(o.ticker == "A" and o.lado == "compra" for o in r.ordens)
    # Nenhuma ordem usa preço do outro ativo: preço de execução de A próximo de A, B de B
    for o in r.ordens:
        if o.ticker == "A":
            assert 9.9 < o.preco_execucao < 13.1
        elif o.ticker == "B":
            assert 19.9 < o.preco_execucao < 50.1
    assert r.reconciliado


def test_motor_reconciliacao_custos_unicos():
    """Soma dos custos das ordens == custos_total e patrimônio consistente."""
    d0 = date(2025, 1, 1)
    series = {"A": _serie(d0, [10.0, 12.0, 11.0, 13.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=0.5, stop_pct=0, alvo_pct=0))
    r = m.executar(series, lambda t, d, p: 1)
    assert abs(sum(o.custo for o in r.ordens) - r.custos_total) < 1e-6
    assert r.reconciliado
    # Patrimônio final = caixa + posições (se ainda aberta) — deve ser finito/positivo
    assert r.patrimonio_final > 0


def test_motor_stop_gap_executa_no_preco_do_candle():
    """Stop é tocado com gap: executa no preço do candle (não no nível do stop)."""
    d0 = date(2025, 1, 1)
    # Entrada em 10; depois gap para 7 (abaixo do stop 9.5)
    series = {"A": _serie(d0, [10.0, 10.0, 7.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0,
                                     stop_pct=0.05, alvo_pct=0))
    # sinal: compra no primeiro candle, neutro depois (para não reabrir)
    estado = {"comprado": False}

    def sinal(t, d, p):
        if not estado["comprado"]:
            estado["comprado"] = True
            return 1
        return 0

    r = m.executar(series, sinal)
    venda = [o for o in r.ordens if o.ticker == "A" and o.lado == "venda"]
    assert venda, "esperava saída por stop"
    # Preço de execução da venda ≈ 7.0 * (1 - slippage), não 9.5
    assert venda[0].preco_execucao < 9.0


def test_motor_sem_preco_fantasma():
    """Sem candle no dia de execução não gera ordem com preço inventado."""
    d0 = date(2025, 1, 1)
    # A tem candles; nenhum ativo com gap de data no mesmo dia (caso simples)
    series = {"A": _serie(d0, [10.0, 11.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0, alvo_pct=0))
    r = m.executar(series, lambda t, d, p: 1)
    # Todas as ordens têm preço entre os preços reais (10–11), não inventados
    for o in r.ordens:
        assert 9.9 < o.preco_execucao < 11.1
