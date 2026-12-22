"""Modelos da especialização por ação e setor (P6-Especialização)."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ResultadoEspecializacao:
    """Comparação global vs setorial vs específico para um conjunto de ativos."""

    # Estratégia global (mesmos parâmetros para todos)
    global_sharpe_oos: float = 0.0
    # Estratégias por setor (parâmetros otimizados por setor)
    setorial_sharpe_oos: float = 0.0
    # Estratégias por ativo (parâmetros otimizados por ativo, com regularização)
    especifico_sharpe_oos: float = 0.0
    # Ganho da especialização (específico - global), e se é estatisticamente justificável
    ganho_especifico: float = 0.0
    ganho_justificavel: bool = False
    # Detalhes por ativo/setor
    detalhe_por_ativo: dict[str, dict[str, float]] = field(default_factory=dict)
    # Controle de múltiplos testes
    n_testes: int = 0
    alpha_corrigido: float = 0.05
    observacoes: str = ""


__all__ = ["ResultadoEspecializacao"]
