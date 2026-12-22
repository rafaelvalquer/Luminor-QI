"""Módulo de especialização por ação e setor (P6-Especialização).

Descobre se estratégias específicas superam a global fora da amostra,
com validação walk-forward, regularização e controle de múltiplos testes.
"""

from core.specialization.engine import especializar_por_ativo_setor
from core.specialization.models import ResultadoEspecializacao

__all__ = ["ResultadoEspecializacao", "especializar_por_ativo_setor"]
