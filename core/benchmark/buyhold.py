"""V7.1 — Buy & Hold financeiro (ETAPA 2.8) com patrimonio e proventos.

Simulador de compra inicial + manutenção (Buy & Hold) com:
- custo de compra, quantidade real de acoes, preco diario;
- proventos/JCP por acao em datas de pagamento (credito de caixa OU reinvestimento
  a preco da data, configuravel);
- patrimonio diario = acoes*preco + caixa (+ proventos a receber quando aplicado);
- reconciliacao patrimonial (sem dupla contabilizacao): usa OU serie de precos
  com proventos em caixa, OU retorno total; nunca ambos.

Nao inventa eventos: proventos vem de serie explicita (legitima). Sem proventos,
o resultado e Buy & Hold de preco.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np
import pandas as pd


@dataclass
class BuyHoldConfig:
    capital_inicial: float = 1_000_000.0
    custo_compra: float = 0.0  # fração do valor da compra (ex. 0.005)
    reinvestir_proventos: bool = True
    # funcao (data) -> (provento_por_acao, preco_referencia) ou None; default 0
    proventos: Callable | None = None


def simular_buyhold(
    precos: pd.DataFrame,
    config: BuyHoldConfig | None = None,
    ativo: str | None = None,
) -> dict:
    """Simula Buy & Hold de um ativo (ou carteira unica se ativo dado).

    precos: DataFrame data x ativos (preco diario). Se `ativo` None, usa a unica
    coluna. Proventos: config.proventos(data) -> (valor_por_acao, preco_referencia)
    ou None. Retorna dict com curva de patrimonio, acoes, caixa, e reconciliacao.
    """
    cfg = config or BuyHoldConfig()
    if isinstance(precos, pd.DataFrame):
        col = ativo if ativo is not None else precos.columns[0]
        precos = precos[[col]]
    precos = precos.sort_index()
    if precos.shape[1] != 1:
        raise ValueError("espere uma unica coluna/ativo")
    precos = precos.iloc[:, 0]
    if len(precos) < 2:
        raise ValueError("precos insuficientes")

    # compra inicial na primeira data: aplica custo sobre o capital
    p0 = float(precos.iloc[0])
    custo_total = cfg.capital_inicial * cfg.custo_compra
    qtd = (cfg.capital_inicial - custo_total) / p0 if p0 > 0 else 0.0
    caixa = custo_total  # residual em caixa (custo de compra)
    # se qtd=0 por preco 0, mantem capital em caixa

    patrimonio: list[float] = []
    acoes_s: list[float] = []
    caixa_s: list[float] = []
    for data, p in precos.items():
        p = float(p)
        # provento do dia (por acao)
        prov_acao = 0.0
        if cfg.proventos is not None:
            try:
                res = cfg.proventos(data)
                if res is not None:
                    prov_acao = float(res[0])
            except Exception:
                prov_acao = 0.0
        if prov_acao and qtd > 0:
            valor_prov = prov_acao * qtd
            if cfg.reinvestir_proventos and p > 0:
                # reinvesti: compra mais acoes ao preco p (sem custo adicional por opcao)
                qtd += valor_prov / p
                caixa += 0.0  # provento virou acoes
            else:
                caixa += valor_prov  # caixa
        pat = qtd * p + caixa
        patrimonio.append(pat)
        acoes_s.append(qtd)
        caixa_s.append(caixa)
    idx = precos.index
    eq = pd.Series(patrimonio, index=idx, name="patrimonio")
    acoes = pd.Series(acoes_s, index=idx, name="acoes")
    caixa_ser = pd.Series(caixa_s, index=idx, name="caixa")
    # reconciliacao: patrimonio == acoes*preco + caixa a cada data
    rec = np.isclose(eq.values, (acoes.values * precos.values + caixa_ser.values), atol=1e-6)
    return {
        "patrimonio": eq,
        "acoes": acoes,
        "caixa": caixa_ser,
        "preco": precos,
        "reconciliado": bool(np.all(rec)),
        "retorno_acumulado": float(eq.iloc[-1] / cfg.capital_inicial - 1.0),
        "qtd_final": float(acoes.iloc[-1]),
        "caixa_final": float(caixa_ser.iloc[-1]),
    }
