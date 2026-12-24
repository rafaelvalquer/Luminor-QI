"""Modelos de dados fundamentalistas (V7 / Fase 1).

Cada registro carrega procedência temporal completa (referência, publicação,
disponibilização, versão, reapresentação, fonte, hash) para permitir
point-in-time estrito. Nenhum dado é inventado aqui: valores vêm do adapter
de coleta (CVM) ou de fixtures explícitas em testes.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any


@dataclass
class VersaoDocumento:
    versao: int = 1
    is_reapresentacao: bool = False
    data_versao: date | None = None
    hash_documento: str | None = None


@dataclass
class Fundamento:
    """Um item contábil de um documento (ex.: linha de DRE/BDF/DCF).

    Campos temporais obrigatórios para modo STRICT:
    - data_referencia: fim do período contábil.
    - data_publicacao: divulgação (ex.: data de assinatura/envio).
    - data_disponibilizacao: disponibilização operacional (>= publicação).
    """
    ativo: str                      # ticker (ex.: PETR4)
    cnpj: str | None = None
    codigo_cvm: str | None = None
    setor: str | None = None
    conta: str | None = None        # conta/linha (ex.: receita_liquida)
    valor: float | None = None       # valor na moeda original (milhares, conforme fonte)
    unidade: str = "mil"
    periodo: str | None = None      # ex.: "2024Q1", "2024L"
    data_referencia: date | None = None
    data_publicacao: date | None = None
    data_disponibilizacao: date | None = None
    fonte: str = "CVM"
    documento: str | None = None    # ex.: ITR/DFP/FRE/IPE
    versao: VersaoDocumento = field(default_factory=VersaoDocumento)
    reuniao: str | None = None      # e.g. "1Q24"
    metadados: dict[str, Any] = field(default_factory=dict)

    def chave_estatica(self) -> tuple:
        return (self.ativo, self.conta, self.periodo, self.versao.versao,
                self.versao.is_reapresentacao)


# Indicadores por setor: quais contas/razões são aplicáveis.
# Bancos/seguradoras: não usam dívida bruta/Líquida/EBITDA industrial.
SETOR_INDICADORES: dict[str, set[str]] = {
    "bancos": {"roe", "roa", "margem_financeira", "cobertura_adequacao_capital",
              "npl_ratio", "liquidez", "cepe"},
    "seguros": {"roe", "roa", "margem_underwriting", "cobertura_resg",
               "liquidez", "solvencia"},
    "industriais": {"roe", "roa", "roic", "margem_liquida", "margem_operacional",
                  "margem_ebitda", "divida_liquida_ebitda", "cobertura_juros",
                  "liquidez_corrente", "crescimento_receita", "conversao_lucro_caixa"},
    "energia": {"roe", "roa", "roic", "margem_liquida", "margem_operacional",
              "divida_liquida_ebitda", "cobertura_juros", "liquidez_corrente",
              "crescimento_receita"},
    "telecom": {"roe", "roa", "roic", "margem_liquida", "margem_operacional",
             "divida_liquida_ebitda", "cobertura_juros", "liquidez_corrente",
             "crescimento_receita"},
    "imobiliario": {"roe", "roa", "margem_liquida", "liquidez_corrente",
                  "crescimento_receita", "conversao_lucro_caixa"},
    "default": {"roe", "roa", "roic", "margem_liquida", "margem_operacional",
             "margem_ebitda", "divida_liquida_ebitda", "cobertura_juros",
             "liquidez_corrente", "crescimento_receita", "conversao_lucro_caixa"},
}


def indicadores_aplicaveis(setor: str | None) -> set[str]:
    return SETOR_INDICADORES.get((setor or "default").lower(), SETOR_INDICADORES["default"])


__all__ = ["VersaoDocumento", "Fundamento", "SETOR_INDICADORES", "indicadores_aplicaveis"]
