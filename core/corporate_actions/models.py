"""Modelos de eventos corporativos para o Corporate Actions Engine.

Define tipos e estruturas de dados para eventos corporativos da B3.
"""

from enum import Enum as PyEnum


class TipoEventoCorporativo(str, PyEnum):
    """Tipos de eventos corporativos suportados."""

    DIVIDENDO = "dividendo"
    JCP = "jcp"  # Juros sobre Capital Próprio
    BONIFICACAO = "bonificacao"
    DESDOBRAMENTO = "desdobramento"
    GRUPAMENTO = "grupamento"
    SUBSCRICAO = "subssecao"
    FUSAO = "fusao"
    INCORPORACAO = "incorporacao"
    ALTERACAO_TICKER = "alteracao_ticker"


__all__ = ["TipoEventoCorporativo"]
