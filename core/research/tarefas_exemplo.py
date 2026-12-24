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
