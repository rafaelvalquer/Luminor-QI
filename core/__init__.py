"""Luminor Quant Lab — Pacote principal de engines."""

from core.config import settings
from core.logging import get_logger, setup_logging

__version__ = "0.1.0"
__author__ = "Luminor Software"
__description__ = "Laboratório de Pesquisa Quantitativo e Plataforma de Inteligência de Investimentos em Tempo Real — B3"

__all__ = ["settings", "setup_logging", "get_logger", "__version__"]
