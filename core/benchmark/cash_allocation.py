"""V7.1 — Remuneração do capital ocioso e alocação dinâmica (ETAPA 3).

Modela patrimônio com parte em renda variável (ações/preços + proventos) e parte
em caixa/renda fixa remunerada por política configurável (CDI 90/100/105/110%,
Selic efetiva, ou 0%). Garante: não se remunera o mesmo capital em ações e RF;
caixa só é remunerado enquanto estiver em caixa (não disponibilidade imediata
assumida para recursos com liquidez restrita — configurável).

Também implementa a função de decisão (ETAPA 30):
    vantagem = retorno_líquido_esperado - cdi_esperado - penalidade_risco
e exposição alocada a partir da vantagem (com limite configurável).

Não contabiliza proventos duas vezes (séries devem ser preço+caixa OU total).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from core.benchmark.cdi import fator_diario


@dataclass
class PoliticaCaixa:
    nome: str
    # fator diario a partir de taxa anualizada (fracao do CDI ou Selic efetiva)
    tipo: str = "cdi"  # "cdi" | "selic" | "zero"
    multiplicador: float = 1.0  # 0.9, 1.0, 1.05, 1.10
    # taxa anualizada base (serie diaria de % a.a.) fornecida pelo chamador
    usar_serie: bool = True


def fator_caixa_diario(taxa_aa: float, politica: PoliticaCaixa, dias_ano: int = 252) -> float:
    """Fator multiplicativo diário do caixa conforme política.

    A taxa_aa e a taxa anualizada da referencia (CDI ou Selic). Aplicacao do
    multiplicador (90/100/105/110%). Nao remunera o mesmo capital em acoes: o
    chamador aplica isto apenas ao caixa.
    """
    if politica.tipo == "zero":
        return 1.0
    t = taxa_aa * politica.multiplicador
    return fator_diario(t, dias_ano)


def simular_alocacao(
    precos_equity: pd.DataFrame,
    rets_equity: pd.DataFrame | None = None,
    proventos: pd.DataFrame | None = None,
    capital_inicial: float = 1_000_000.0,
    exposicao: pd.Series | pd.DataFrame | float = 1.0,
    politica_caixa: PoliticaCaixa | None = None,
    taxa_caixa_aa: pd.Series | None = None,
    custo_diario: float = 0.0,
    dias_ano: int = 252,
) -> dict:
    """Simula alocacao dinamica entre equity (acoes) e caixa remunerado.

    - precos_equity: DataFrame data x ativos (preco). Se rets/proventos nao
      fornados, usa retorno de preco (sem proventos; ver DATA_INTEGRITY).
    - exposicao: fracao (0..1) do capital em equity por data (Series escalar ou
      DataFrame por ativo). O resto va para caixa.
    - politica_caixa + taxa_caixa_aa: remuneracao do caixa (CDI/Selic). Se
      politica zero/none, caixa nao remunera.
    Retorna dict com patrimonio, equity_value, caixa, exposicao_media, metricas.
    """
    if isinstance(precos_equity, pd.Series):
        precos_equity = precos_equity.to_frame("A")
    precos_equity = precos_equity.sort_index()
    if rets_equity is None:
        rets_equity = precos_equity.pct_change(fill_method=None)
    if proventos is None:
        proventos = pd.DataFrame(0.0, index=precos_equity.index, columns=precos_equity.columns)
    if isinstance(exposicao, (int, float)):
        exp = pd.Series(float(exposicao), index=precos_equity.index)
    else:
        exp = pd.Series(exposicao).reindex(precos_equity.index).ffill().fillna(0.0).astype(float)
    exp = exp.clip(0.0, 1.0)
    if politica_caixa is None:
        politica_caixa = PoliticaCaixa("zero", tipo="zero")

    # cartera de equity: pesos iguais entre ativos (ou unico)
    n_assets = precos_equity.shape[1]
    pesos = pd.DataFrame(1.0 / n_assets, index=precos_equity.index, columns=precos_equity.columns)

    # retorno por acao (preco + proventos) sem dupla contabilizacao:
    # rets_equity e de preco; proventos entram como retorno extra no dia
    prov_ret = (proventos.reindex_like(precos_equity).fillna(0.0) /
              precos_equity.replace(0, np.nan)).fillna(0.0)
    rets_total = rets_equity.fillna(0.0) + prov_ret
    rets_total = rets_total.clip(-1.0, None)  # evitar < -100% num dia
    rets_eq = (rets_total * pesos).sum(axis=1)  # retorno da carteira de equity
    # taxa caixa anualizada por data
    if taxa_caixa_aa is None:
        taxa_caixa_aa = pd.Series(0.0, index=precos_equity.index)
    taxa_caixa_aa = pd.Series(taxa_caixa_aa).reindex(precos_equity.index).ffill().fillna(0.0).astype(float)

    cap = float(capital_inicial)
    pats, eqs, cxs = [], [], []
    for i, data in enumerate(precos_equity.index):
        e = float(exp.iloc[i]) if hasattr(exp, "iloc") else float(exp)
        r_eq = float(rets_eq.iloc[i]) if i < len(rets_eq) else 0.0
        if politica_caixa.tipo == "zero":
            r_cx = 0.0
        else:
            t = float(taxa_caixa_aa.iloc[i]) if i < len(taxa_caixa_aa) else 0.0
            f = fator_caixa_diario(t, politica_caixa, dias_ano)
            r_cx = f - 1.0
        # aplicacao ao capital total (rebalanco diario entre equity e caixa)
        rend = e * r_eq + (1.0 - e) * r_cx - custo_diario
        cap *= (1.0 + rend)
        pats.append(cap)
        eqs.append(cap * e)
        cxs.append(cap * (1.0 - e))
    idx = precos_equity.index
    return {
        "patrimonio": pd.Series(pats, index=idx, name="patrimonio"),
        "valor_equity": pd.Series(eqs, index=idx, name="equity"),
        "caixa": pd.Series(cxs, index=idx, name="caixa"),
        "exposicao": exp,
        "exposicao_media": float(exp.mean()),
        "tempo_fora_mercado": float((exp <= 0).mean()),
        "retorno_acumulado": float(pats[-1] / capital_inicial - 1.0),
        "politica_caixa": politica_caixa.nome,
    }


def vantagem_esperada(ret_esperado_liq: float, cdi_esperado: float,
                    penalidade_risco: float = 0.0) -> float:
    """ETAPA 30: vantagem esperada sobre a alternativa de renda fixa/CDI."""
    return float(ret_esperado_liq - cdi_esperado - penalidade_risco)


def exposicao_desde_vantagem(vantagem: float, ecota: float = 1.0,
                           max_exposicao: float = 1.0) -> float:
    """Mapeia vantagem para exposicao em [0, max_exposicao] (0 se vantagem<=0).

    Simpleza explicita (testavel): exp = clip(vantagem / ecota, 0, max).
    Nao e otimo; serve como estrutura pesquisavel (testar funcoes de utilidade).
    """
    if vantagem <= 0:
        return 0.0
    return float(np.clip(vantagem / ecota, 0.0, max_exposicao))
