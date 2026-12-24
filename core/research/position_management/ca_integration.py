"""V7.4 — Integracao CA ao APM / MotorExecucao (ETAPA 8/26).

Garante que desdobramentos/grupamentos/bonificacoes NÃO disparem stop/tp/trailing
artificialmente e que quantidades/custo médio/alvos sejam convertidos corretamente.

Lógica: mantém-se referências em termos do PREÇO DE ENTRADA (ou ajustado) e um
fator acumulado de capital desde a entrada. Ao aplicar um evento de capital (F),
a quantidade é multiplicada por F e os níveis de risco (stop/alvo/trailing) são
convertidos para o novo preço bruto por /F (desdobramento) ou *F (grupamento) —
ou seja, o nível RELATIVO ao preço é preservado. Sem isso, um desdobramento 2x
criaria um stop "artificial" no meio do preço (falso stop) e um tp falso.

Fornecido eventos CONFIRMADos (em teste, sintéticos). Eventos futuros não afetam
decisões passadas (PIT). NAO confirma eventos reais.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal


@dataclass
class PosicaoCA:
    """Posicao com fator de capital acumulado desde a entrada.

    Precos em termos BRUTOS (COTAHIST). `fator_acum` = produto dos fatores de
    capital desde a entrada (1 sem eventos). Para converter um nivel definido em
    termos do preco de entrada (ou ajustado) para o preco bruto atual:
        nivel_bruto = nivel_referencia / fator_acum  (desdobramento reduz preco)
    """
    quantidade: float
    preco_entrada_bruto: float
    fator_acum: float = 1.0  # produto de F (Decimal -> float) desde a entrada
    stop_bruto: float | None = None       # em preco bruto ATUAL (já convertido)
    alvo_bruto: float | None = None
    trailing_ref_bruto: float | None = None  # referência de pico em bruto
    qtd_original: float | None = None

    def __post_init__(self):
        if self.qtd_original is None:
            self.qtd_original = self.quantidade

    # --- conversao de niveis (em preco bruto) ---
    def aplicar_evento_capital(self, fator: float, qtd_venda: float | None = None) -> None:
        """Aplica evento de capital (F) na posicao: quantidade *= F; niveis de risco
        (stop/alvo/trailing) convertemos para o novo preco bruto (dividimos por F),
        preservando o nivel relativo. Nao dispara stop/tp (apenas atualiza referencia).
        """
        if fator is None or fator == 0:
            return
        self.quantidade *= fator
        self.fator_acum *= fator
        # niveis em bruto: dividir por F (preço cai em desdobramento -> stop/tp caem)
        if self.stop_bruto is not None:
            self.stop_bruto = self.stop_bruto / fator
        if self.alvo_bruto is not None:
            self.alvo_bruto = self.alvo_bruto / fator
        if self.trailing_ref_bruto is not None:
            self.trailing_ref_bruto = self.trailing_ref_bruto / fator

    def atualizar_pico(self, preco: float) -> float:
        self.trailing_ref_bruto = (preco if self.trailing_ref_bruto is None
                                  else max(self.trailing_ref_bruto, preco))
        return self.trailing_ref_bruto

    def stop_atual(self, distancia_pct: float | None = None) -> float | None:
        """Stop efetivo: se trailing configurado, max(stop, pico*(1-dist)); senão stop."""
        base = self.stop_bruto
        if distancia_pct is not None and self.trailing_ref_bruto is not None:
            cand = self.trailing_ref_bruto * (1 - distancia_pct)
            base = cand if base is None else max(base, cand)
        return base


def ajustar_niveis_evento(stop: float | None, alvo: float | None, fator: float) -> tuple:
    """Converte stop/alvo (em preco bruto anterior) para o novo preco bruto pos-evento."""
    f = float(fator)
    if f == 0:
        return stop, alvo
    return (None if stop is None else stop / f,
            None if alvo is None else alvo / f)


def evento_afeta_decisao_passada(data_evento: date, data_decisao: date) -> bool:
    """PIT: evento apos a decisao nao pode afetar decisao passada."""
    return data_evento <= data_decisao
