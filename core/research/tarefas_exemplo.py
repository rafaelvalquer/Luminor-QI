"""Tarefas exemplo picklaveis (top-level) para o orquestrador paralelo e testes.

Funcoes de modulo (não aninhadas) para serem pickled/spawn-safe no Windows.
"""

def dobra(x):
    return x * 2


def falha(x):
    if x == 3:
        raise ValueError("boom")
    return x


def soma(x):
    return sum(x)


def backtest_simples(x):
    """Tarefa 'financeira' simples: soma ponderada determinista (p/ verificacao)."""
    # x = dict(com capital, rets list, taxa)
    cap = x.get("capital", 1000.0)
    rets = x.get("rets", [0.001, -0.002, 0.003])
    taxa = x.get("taxa", 0.0)
    eq = cap
    for r in rets:
        eq *= (1 + r - taxa)
    return round(eq, 6)


def apm_config_eval(x):
    """Evalua uma config APM (dicionário) deterministicamente."""
    pct = x.get("pct", 0.5)
    alvos = x.get("alvos", [0.03, 0.06])
    # retorno esperado simulado: fracao realizada a alvos vs integral (proxy)
    return {"pct": pct, "n_alvos": len(alvos), "score": sum(alvos) * pct}


def avaliar_politica_apm(x):
    """Tarefa financial: roda MotorExecucao com uma politica APM (serializável).

    x = {
      "caminho": list de closes (float),
      "politica": dict com chaves scale_out/trailing/breakeven/recovery (ou {}),
      "capital": float,
    }
    Retorna dict com acc, reconciliado, n_ordens, n_vendas_parciais, custos.
    Importa engine dentro da funcao (pickling da funcao top-level e ok; o motor
    e importado no worker).
    """
    from core.execution.engine import MotorExecucao, ExecucaoConfig
    from core.research.position_management import (APMConfig, ScaleOutPolicy,
        TrailingStopPolicy, BreakEvenPolicy, CapitalRecoveryPolicy, GestorAPM)

    caminho = x["caminho"]
    cap = x.get("capital", 100_000.0)
    p = x.get("politica", {})

    def _pol(nome, **kw):
        return {"scale_out": ScaleOutPolicy, "trailing": TrailingStopPolicy,
                "breakeven": BreakEvenPolicy, "recovery": CapitalRecoveryPolicy}[nome](**kw)

    scale_out = trailing = breakeven = recovery = None
    if "scale_out" in p:
        scale_out = ScaleOutPolicy(alvos=p["scale_out"].get("alvos", [0.03]),
                                  percentuais=p["scale_out"].get("percentuais", [0.5]))
    if "trailing" in p:
        trailing = TrailingStopPolicy(**p["trailing"])
    if "breakeven" in p:
        breakeven = BreakEvenPolicy(**p["breakeven"])
    if "recovery" in p:
        recovery = CapitalRecoveryPolicy(alvos=p["recovery"].get("alvos", [1.0]))

    cfg = ExecucaoConfig(capital_inicial=cap, taxa_corretagem=0.0, taxa_emolumentos=0.0,
                        slippage=0.0, fator_alocacao=1.0, stop_pct=0.0, alvo_pct=0.0,
                        desfase_execucao=1)
    motor = MotorExecucao(cfg)
    # serie OHLC a partir dos closes (high/low = close*1.001/0.999)
    n = len(caminho)
    serie = [(f"t{i}", caminho[i], caminho[i] * 1.001, caminho[i] * 0.999, caminho[i])
             for i in range(n)]
    apm = APMConfig(scale_out=scale_out, trailing=trailing,
                   breakeven=breakeven, capital_recovery=recovery)
    gestor = GestorAPM(apm) if any([scale_out, trailing, breakeven, recovery]) else None
    # entrada: sempre long (sinal 1) enquanto vigoroso; aqui simples: compra no inicio, mantem
    def sinal(t, bar, price):
        return 1
    res = motor.executar({"A": serie}, sinal=sinal, gestor=gestor)
    # estatisticas basicas
    n_parcial = sum(1 for o in res.ordens if o.lado == "venda"
                    and ("scaleout" in (o.observacoes or "") or "recovery" in (o.observacoes or "")))
    return {"acc": float(res.patrimonio_serie[-1] / cap - 1) if res.patrimonio_serie else 0.0,
            "reconciliado": bool(res.reconciliado),
            "n_ordens": len(res.ordens),
            "n_vendas_parciais": n_parcial,
            "caixa_final": float(res.caixa_final),
            "patrimonio_final": float(res.patrimonio_final)}
