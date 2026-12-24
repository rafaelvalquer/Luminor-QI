"""V7.1 — Benchmark CDI (ETAPA 2.5).

Constrói a curva patrimonial do CDI a partir das taxas diárias reais (série SGS 12,
CDI diário, % a.a.), com capitalização composta diária e respeito à unidade oficial.

Regras:
- A série SGS 12 informa a taxa **anualizada (% a.a.)** do CDI para a data.
  O fator multiplicativo por dia de pregão é (1 + taxa_aa)^(1/dias_ano).
  `dias_ano` (default 252) representa a convenção de pregões/ano; pode ser ajustado.
- Não tratar taxa anualizada como diária (não usar taxa_aa direto como retorno diário).
- Cenários: CDI bruto (100%), líquido (configurável), 90%, 100%, 105%, 110% do CDI.
  Os percentuais são cenários comparativos, não ofertas garantidas.
- Tributação/custos configuráveis (cenário financeiro), aplicados sobre o rendimento.

Point-in-time: usa o valor da série para a data de referência (SGS sem vintages;
ver SGS_AUDIT.md — limite documentado).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

import numpy as np
import pandas as pd


@dataclass
class CenarioCDI:
    nome: str
    multiplicador: float  # fração do CDI aplicada (1.0 = 100%)
    imposto_rendimento: float = 0.0  # alíquota sobre o rendimento (0..1)
    custo_diario: float = 0.0  # custo por dia (decimal, ex. 0.00005)


CENARIOS_PADRAO: dict[str, CenarioCDI] = {
    "cdi_bruto_100": CenarioCDI("CDI bruto 100%", 1.00, 0.0),
    "cdi_liquidado_100": CenarioCDI("CDI líquido 100%", 1.00, 0.15),
    "cdi_90": CenarioCDI("90% do CDI", 0.90, 0.0),
    "cdi_100": CenarioCDI("100% do CDI", 1.00, 0.0),
    "cdi_105": CenarioCDI("105% do CDI", 1.05, 0.0),
    "cdi_110": CenarioCDI("110% do CDI", 1.10, 0.0),
}


def fator_diario(taxa_aa: float, dias_ano: int = 252) -> float:
    """Fator multiplicativo de um dia a partir de taxa anualizada (% a.a.).

    taxa_aa é a fração anual (ex.: 0.10 = 10% a.a.). Fator diário =
    (1 + taxa_aa)^(1/dias_ano). Preserva a unidade: não usar taxa_aa como retorno diário.
    """
    if dias_ano <= 0:
        raise ValueError("dias_ano deve ser > 0")
    if (1.0 + taxa_aa) <= 0:
        raise ValueError("taxa_aa torna (1+taxa) <= 0; impossível capitalizar")
    return float((1.0 + taxa_aa) ** (1.0 / dias_ano))


def curva_cdi(
    taxas_aa: pd.Series,
    cenario: CenarioCDI | None = None,
    capital_inicial: float = 1.0,
    dias_ano: int = 252,
) -> pd.Series:
    """Curva patrimonial CDI a partir de uma série de taxas anuais por data.

    taxas_aa: série indexada por data com taxa anualizada (% a.a.) do CDI.
    Aplicado: capital *= fator_diario(taxa_aa * multiplicador) * (1 - imposto_sobre
    o rendimento do dia) - custo_diario. O imposto é simplificado sobre o retorno
    do dia (estrutura configurável; para rigor, aplicar por faixa conforme regras).
    Retorna série do patrimônio por data (mesmo índice).
    """
    if cenario is None:
        cenario = CENARIOS_PADRAO["cdi_bruto_100"]
    s = taxas_aa.dropna()
    if len(s) == 0:
        return pd.Series(dtype=float)
    cap = float(capital_inicial)
    out: list[float] = []
    for _, taxa in s.items():
        t = float(taxa) * cenario.multiplicador
        f = fator_diario(t, dias_ano)
        rendimento_dia = f - 1.0
        # imposto sobre o rendimento do dia (simplificação configurável)
        rendimento_liq = rendimento_dia * (1.0 - cenario.imposto_rendimento)
        cap *= (1.0 + rendimento_liq - cenario.custo_diario)
        out.append(cap)
    return pd.Series(out, index=s.index, name=f"patrimonio_{cenario.nome}")


def verificar_serie_cdi(taxas_aa: pd.Series, ancoras: dict[int, tuple[float, float]] | None = None
                     ) -> dict:
    """Verifica se uma serie de taxas e plausivel como CDI/Selic diario.

    ancoras: {ano: (min_esperado, max_esperado)} (media anual). Default usa
    historicos conhecidos (~14% em 2015, ~13.7% em 2023). Se fora de faixa,
    marca nao_verificado (ex.: placeholder ~4-5%).
    """
    if ancoras is None:
        ancoras = {2015: (0.10, 0.25), 2023: (0.10, 0.25)}
    s = pd.Series(taxas_aa).dropna()
    if len(s) == 0:
        return {"verificado": False, "motivo": "serie_vazia"}
    idx = pd.DatetimeIndex(pd.to_datetime(s.index))
    detalhe = {}
    ok = True
    for ano, (lo, hi) in ancoras.items():
        m = idx.year == ano
        if not m.any():
            detalhe[ano] = {"sem_dados": True}
            ok = False
            continue
        media = float(s[m].mean())
        dentro = lo <= media <= hi
        detalhe[ano] = {"media": media, "faixa": (lo, hi), "dentro": dentro}
        if not dentro:
            ok = False
    return {"verificado": ok, "detalhe": detalhe}


def curva_cdi_multi_cenarios(
    taxas_aa: pd.Series,
    cenarios: dict[str, CenarioCDI] | None = None,
    capital_inicial: float = 1.0,
    dias_ano: int = 252,
) -> pd.DataFrame:
    """Retorna DataFrame data x cenario com as curvas patrimoniais."""
    if cenarios is None:
        cenarios = CENARIOS_PADRAO
    cols = {nome: curva_cdi(taxas_aa, c, capital_inicial, dias_ano)
            for nome, c in cenarios.items()}
    return pd.DataFrame(cols).sort_index()
