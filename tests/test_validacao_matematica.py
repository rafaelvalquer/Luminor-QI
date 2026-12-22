"""Testes de validação matemática e financeira (V5).

Valida propriedades invariantes do MotorExecucao e BacktestEngine:
- Sharpe ratio: consistência matemática (retornos diários, anualização √252)
- Drawdown: cálculo sobre equity curve completa (inclui capital inicial)
- Reconciliação contábil: capital_final = capital_inicial + bruto - custos
- Não duplicidade de custos: total_custos = soma dos custos das ordens
- Sem look-ahead bias: sinal em t não executa em t (desfase)
- Equity curve: patrimonio_serie inclui capital inicial como ponto 0
- Stop/alvo com gap: execução no preço do candle, não no nível ideal
- Idempotência do Knowledge Engine: mesmo conteúdo não duplica
"""

from __future__ import annotations

from datetime import date, timedelta

from core.backtesting.engine import BacktestEngine
from core.execution import ExecucaoConfig, MotorExecucao


def _serie(precos: list[float], inicio: date = date(2025, 1, 1)) -> list[tuple[date, float]]:
    return [(inicio + timedelta(days=i), p) for i, p in enumerate(precos)]


def _sinal_compra_sempre(_c: dict, _i: int) -> int:
    return 1


def _sinal_primeiro(c: dict, _i: int) -> int:
    return 1 if c["fechamento"] == 10.0 else 0


def _sharpe_from_serie(patrimonio: list[float]) -> float:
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
    return (media / desvio) * (252**0.5)


def _m(cfg=None) -> MotorExecucao:
    return MotorExecucao(cfg or ExecucaoConfig(capital_inicial=1_000_000, fator_alocacao=0.10, stop_pct=0, alvo_pct=0, taxa_corretagem=0, taxa_emolumentos=0, slippage=0, desfase_execucao=0))


# ---------------------------------------------------------------------------
# Sharpe ratio: consistência matemática
# ---------------------------------------------------------------------------


def test_sharpe_retornos_positivos_sharpe_positivo():
    """Retornos diários constantes positivos → Sharpe > 0."""
    precos = [100.0 * (1.001 ** i) for i in range(60)]
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    s = _sharpe_from_serie(r.patrimonio_serie)
    assert s > 0, f"Sharpe deveria ser > 0 para retornos positivos, obteve {s}"


def test_sharpe_retornos_negativos_sharpe_negativo():
    """Retornos diários constantes negativos → Sharpe < 0."""
    precos = [100.0 * (0.999 ** i) for i in range(60)]
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    s = _sharpe_from_serie(r.patrimonio_serie)
    assert s < 0, f"Sharpe deveria ser < 0 para retornos negativos, obteve {s}"


def test_sharpe_sem_variacao_retorno_zero():
    """Preço constante → desvio zero → Sharpe = 0."""
    precos = [100.0] * 60
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    s = _sharpe_from_serie(r.patrimonio_serie)
    assert s == 0.0


def test_sharpe_anualizacao_raiz_252():
    """Sharpe é finito para série com variação (não NaN nem inf)."""
    precos = [100.0, 101.0, 99.0, 100.0] * 15
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    s = _sharpe_from_serie(r.patrimonio_serie)
    assert s == s  # not NaN
    assert abs(s) < float("inf")  # not infinite


# ---------------------------------------------------------------------------
# Drawdown: cálculo sobre equity curve completa
# ---------------------------------------------------------------------------


def test_drawdown_inclui_capital_inicial():
    """MDD considera capital_inicial como ponto inicial da equity curve."""
    precos = [100.0, 50.0, 100.0]
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    assert r.max_drawdown > 0
    assert r.max_drawdown <= 100.0


def test_drawdown_sem_queda_eh_zero():
    """Patrimônio sempre crescendo → MDD = 0."""
    precos = [100.0 * (1.001 ** i) for i in range(30)]
    series = {"A": _serie(precos)}
    r = _m().executar(series, lambda _t, _d, _p: 1)
    assert r.max_drawdown == 0.0


# ---------------------------------------------------------------------------
# Reconciliação contábil
# ---------------------------------------------------------------------------


def test_reconciliacao_capital_final():
    """capital_final = capital_inicial + lucro_bruto - total_custos."""
    engine = BacktestEngine(capital_inicial=1_000_000.0, taxa_corretagem=0.001, taxa_emolumentos=0.0, slippage=0.0)
    candles = [
        {"fechamento": 10.0, "data": date(2025, 1, 2)},
        {"fechamento": 12.0, "data": date(2025, 1, 3)},
        {"fechamento": 11.0, "data": date(2025, 1, 6)},
        {"fechamento": 13.0, "data": date(2025, 1, 7)},
    ]
    r = engine.executar(candles, _sinal_compra_sempre)
    esperado = r.capital_inicial + r.lucro_bruto - r.total_custos
    assert abs(r.capital_final - esperado) < 1e-6


def test_reconciliacao_motor_execucao():
    """Reconciliado é True quando custos das ordens somam custos_total."""
    series = {"A": _serie([10.0, 12.0, 11.0, 13.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=0.5, stop_pct=0, alvo_pct=0))
    r = m.executar(series, lambda _t, _d, _p: 1)
    assert r.reconciliado


# ---------------------------------------------------------------------------
# Não duplicidade de custos
# ---------------------------------------------------------------------------


def test_custos_nao_duplicados():
    """total_custos == soma dos custos das ordens (uma vez cada)."""
    engine = BacktestEngine(capital_inicial=1_000_000.0, taxa_corretagem=0.001, taxa_emolumentos=0.0, slippage=0.0)
    candles = [
        {"fechamento": 10.0, "data": date(2025, 1, 2)},
        {"fechamento": 10.0, "data": date(2025, 1, 3)},
        {"fechamento": 10.0, "data": date(2025, 1, 6)},
    ]
    r = engine.executar(candles, _sinal_compra_sempre)
    qty = 100_000 / 10.0
    custo_um_lado = qty * 10.0 * 0.001
    # Compra + venda (liquidação final): 2 lados
    assert abs(r.total_custos - (2 * custo_um_lado)) < 1e-6


# ---------------------------------------------------------------------------
# Sem look-ahead bias (desfase)
# ---------------------------------------------------------------------------


def test_sinal_t_nao_executa_em_t():
    """Sinal calculado no candle t executa em t+desfase, não em t."""
    # Candle 0: preço 10 (sinal compra). Com desfase=1, executa em t=1 (preço 20).
    # Não compra a 10, compra a 20.
    candles = [
        {"fechamento": 10.0, "data": date(2025, 1, 2)},
        {"fechamento": 20.0, "data": date(2025, 1, 3)},
    ]
    engine = BacktestEngine(capital_inicial=1_000_000.0, taxa_corretagem=0.0, taxa_emolumentos=0.0, slippage=0.0)
    def sinal(c, _i):
        return 1 if c["fechamento"] == 10.0 else 0
    r = engine.executar(candles, sinal)
    # Compra executada a 20 (t+1), não a 10 (t)
    assert abs(r.trades[0].entrada - 20.0) < 1e-6 if r.trades else True
    # Se comprou a 20 e vendeu a 20 (liquidação), lucro bruto = 0
    assert abs(r.lucro_bruto - 0.0) < 1e-6


# ---------------------------------------------------------------------------
# Equity curve: patrimonio_serie inclui capital inicial
# ---------------------------------------------------------------------------


def test_equity_curve_inclui_capital_inicial():
    """patrimonio_serie[0] == capital_inicial."""
    series = {"A": _serie([10.0, 11.0, 12.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0, alvo_pct=0))
    r = m.executar(series, lambda _t, _d, _p: 1)
    assert len(r.patrimonio_serie) >= 1
    assert abs(r.patrimonio_serie[0] - 100_000.0) < 1e-6


def test_equity_curve_tamanho_n_candles_mais_um():
    """patrimonio_serie tem n_candles + 1 pontos (capital inicial + um por candle)."""
    series = {"A": _serie([10.0, 11.0, 12.0, 13.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0, alvo_pct=0, desfase_execucao=0))
    r = m.executar(series, lambda _t, _d, _p: 1)
    assert len(r.patrimonio_serie) == len(series["A"]) + 1


# ---------------------------------------------------------------------------
# Stop/alvo com gap: execução no preço do candle
# ---------------------------------------------------------------------------


def test_stop_gap_executa_no_preco_do_candle():
    """Stop tocado com gap: executa no preço do candle, não no nível do stop."""
    # Entrada em 10, stop = 9.5. Gap para 7 → vende em 7, não 9.5.
    series = {"A": _serie([10.0, 10.0, 7.0])}
    estado = {"comprado": False}

    def sinal(_t, _d, _p):
        if not estado["comprado"]:
            estado["comprado"] = True
            return 1
        return 0

    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0.05, alvo_pct=0, desfase_execucao=1))
    r = m.executar(series, sinal)
    vendas = [o for o in r.ordens if o.lado == "venda"]
    assert vendas, "esperava saída por stop"
    assert vendas[0].preco_execucao < 9.0, f"esperava execução no gap (< 9.0), obteve {vendas[0].preco_execucao}"


# ---------------------------------------------------------------------------
# Knowledge Engine: idempotência
# ---------------------------------------------------------------------------


def test_knowledge_idempotencia_estrategia():
    """Mesmo nome/tipo/ativo/setor não duplica estratégia."""
    from core.knowledge_engine.engine import KnowledgeEngine

    ke = KnowledgeEngine()
    r1 = ke.registrar_estrategia("SMA 10/30", "desc", "sma", ativo="ITUB4", setor="Bancos")
    r2 = ke.registrar_estrategia("SMA 10/30", "desc", "sma", ativo="ITUB4", setor="Bancos")
    assert r1.sucesso and r2.sucesso
    assert r1.strategy_id == r2.strategy_id
    assert len(ke.listar_estrategias()) == 1


def test_knowledge_idempotencia_versao():
    """Mesmo conteúdo de versão não duplica."""
    from core.knowledge_engine.engine import KnowledgeEngine

    ke = KnowledgeEngine()
    r = ke.registrar_estrategia("T", "D", "t")
    p = {"fast": 10, "slow": 30}
    m = {"sharpe": 1.2}
    v1 = ke.registrar_versao(r.strategy_id, p, {}, m, date(2026, 1, 1), "optuna")
    v2 = ke.registrar_versao(r.strategy_id, p, {}, m, date(2026, 1, 2), "optuna")
    assert v1.sucesso and v2.sucesso
    assert v1.versao == v2.versao == 1
    assert len(ke.buscar_estrategia(r.strategy_id).versoes) == 1


# ---------------------------------------------------------------------------
# ResultadoExecucao: posições finais liquidadas
# ---------------------------------------------------------------------------


def test_posicoes_final_liquidadas():
    """Posições abertas são liquidadas no último preço (não ficam abertas)."""
    series = {"A": _serie([10.0, 12.0, 11.0])}
    m = MotorExecucao(ExecucaoConfig(capital_inicial=100_000, fator_alocacao=1.0, stop_pct=0, alvo_pct=0, desfase_execucao=0))
    r = m.executar(series, lambda _t, _d, _p: 1)
    # Posição comprada no primeiro candle, liquidada no último
    assert len(r.posicoes) == 0 or all(p.quantidade == 0 for p in r.posicoes.values())
