"""Estado de posicao para estrategias profissionais.

Distingue: entrada, manutencao, saida, ausencia de sinal.
Garante que cruzamentos nao encerrem posicoes sem novo cruzamento.
"""
from __future__ import annotations

from enum import Enum
from dataclasses import dataclass, field


class EstadoPosicao(Enum):
    FLAT = "flat"
    LONG = "long"
    SHORT = "short"


@dataclass
class PosicaoState:
    estado: EstadoPosicao = EstadoPosicao.FLAT
    entrada_preco: float = 0.0
    entrada_data: object = None
    quantidade: float = 0.0
    stop: float = 0.0
    alvo: float = 0.0
    trailing: float = 0.0
    parcial_realizada: float = 0.0

    def entrar_long(self, preco, data, qty, stop=0.0, alvo=0.0):
        self.estado = EstadoPosicao.LONG
        self.entrada_preco = preco
        self.entrada_data = data
        self.quantidade = qty
        self.stop = stop
        self.alvo = alvo
        self.trailing = stop
        self.parcial_realizada = 0.0

    def entrar_short(self, preco, data, qty, stop=0.0, alvo=0.0):
        self.estado = EstadoPosicao.SHORT
        self.entrada_preco = preco
        self.entrada_data = data
        self.quantidade = qty
        self.stop = stop
        self.alvo = alvo
        self.trailing = stop
        self.parcial_realizada = 0.0

    def sair(self):
        self.estado = EstadoPosicao.FLAT
        self.quantidade = 0.0
        self.parcial_realizada = 0.0

    def is_flat(self) -> bool:
        return self.estado == EstadoPosicao.FLAT

    def is_long(self) -> bool:
        return self.estado == EstadoPosicao.LONG

    def is_short(self) -> bool:
        return self.estado == EstadoPosicao.SHORT