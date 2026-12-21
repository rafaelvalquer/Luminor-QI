"""Point-in-Time Data Manager.

Exporta o gerenciador de controle temporal para evitar look-ahead bias.
"""

from core.point_in_time.manager import (
    AcessoTemporal,
    PointInTimeManager,
)

__all__ = ["AcessoTemporal", "PointInTimeManager"]
