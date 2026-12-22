"""Modelos de dados do Knowledge Engine (P9).

Registra estratégias com identificação, versão, parâmetros, regras e
rastreabilidade completa (origem, versão, data, parâmetros, métricas).
Seguindo o princípio point-in-time: todo dado tem data de referência,
divulgação, disponibilização, coleta, versão e origem.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any


@dataclass
class Strategy:
    """Identificação de uma estratégia na base de conhecimento."""

    id: str
    nome: str
    descricao: str
    tipo: str  # ex: "sma_crossover", "mean_reversion", "momentum"
    ativo: str | None = None  # ticker se específico, None se genérica
    setor: str | None = None
    criado_em: datetime = field(default_factory=datetime.now)
    atualizado_em: datetime = field(default_factory=datetime.now)
    versao_atual: int = 0
    ativa: bool = True
    # Estado de homologação (auditoria P9/A7): PENDENTE | VALIDADO | HOMOLOGADO | DESATIVADA
    estado_homologacao: str = "PENDENTE"
    # Critérios de desativação (motivos que geram DESATIVADA)
    criterios_desativacao: list[str] = field(default_factory=list)
    desativada_em: datetime | None = None
    historico_alteracoes: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class StrategyVersion:
    """Versão de uma estratégia com parâmetros, regras e métricas."""

    id: str
    strategy_id: str
    versao: int
    parametros: dict[str, Any]
    regras: dict[str, Any]  # regras de entrada/saída/stop/alvo
    metricas: dict[str, float]  # métricas de validação (Sharpe, CAGR, etc.)
    data_criacao: date
    origem: str  # ex: "backtest", "walk_forward", "purged_cv"
    observacoes: str = ""
    dados_referencia: dict[str, Any] | None = None  # período, fonte, etc.


@dataclass
class KnowledgeEntry:
    """Entrada na base de conhecimento com rastreabilidade completa."""

    id: str
    strategy_id: str
    versao_id: str
    tipo: str  # "descoberta", "validacao", "rejeicao", "promocao"
    descricao: str
    data_registro: datetime = field(default_factory=datetime.now)
    origem_dados: str = ""  # fonte dos dados usados
    periodo_inicio: date | None = None
    periodo_fim: date | None = None
    observacoes: str = ""
    tags: list[str] = field(default_factory=list)


@dataclass
class StrategyRecord:
    """Registro completo de uma estratégia com todas as versões."""

    strategy: Strategy
    versoes: list[StrategyVersion] = field(default_factory=list)
    conhecimento: list[KnowledgeEntry] = field(default_factory=list)

    def versao_mais_recente(self) -> StrategyVersion | None:
        if not self.versoes:
            return None
        return max(self.versoes, key=lambda v: v.versao)


__all__ = ["Strategy", "StrategyVersion", "KnowledgeEntry", "StrategyRecord"]
