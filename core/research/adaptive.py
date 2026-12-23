"""Módulo de Adaptive Strategy Intelligence Engine (V6 — Fase 7).

Implementa camada de inteligência que seleciona/combina estratégias
conforme o contexto do mercado. Inclui:
- Seleção dinâmica de modelos (baseada em desempenho histórico)
- Ponderação adaptativa (Bayesian Model Averaging simplificado)
- Ensemble de estratégias
- Decisão de não operar (rejeitar oportunidades)

Referências:
- Hoeting et al. (1999): Bayesian Model Averaging
- Raftery et al. (2010): Dynamic Model Averaging
- López de Prado (2018): Meta-labeling
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np


class EstrategiaContextual:
    """Representa uma estratégia com histórico de desempenho por contexto."""

    def __init__(self, nome: str, peso_inicial: float = 1.0):
        self.nome = nome
        self.peso = peso_inicial
        self.historico_retornos: list[float] = []
        self.historico_contexto: list[dict[str, Any]] = []

    def registrar_resultado(self, retorno: float, contexto: dict[str, Any] | None = None) -> None:
        self.historico_retornos.append(retorno)
        self.historico_contexto.append(contexto or {})

    def desempenho_recente(self, janela: int = 20) -> float:
        """Retorno médio recente (últimos `janela` trades)."""
        if not self.historico_retornos:
            return 0.0
        recentes = self.historico_retornos[-janela:]
        return float(np.mean(recentes))

    def desempenho_por_contexto(self, contexto: dict[str, Any], janela: int = 50) -> float:
        """Desempenho médio em contextos similares."""
        if not self.historico_retornos:
            return 0.0
        # Filtrar por similaridade de contexto (mesmo regime)
        indices = []
        for i, ctx in enumerate(self.historico_contexto):
            if ctx.get("regime") == contexto.get("regime"):
                indices.append(i)
        if not indices:
            return self.desempenho_recente(janela)
        retornos_similares = [self.historico_retornos[i] for i in indices[-janela:]]
        return float(np.mean(retornos_similares)) if retornos_similares else 0.0

    def volatilidade_retornos(self, janela: int = 20) -> float:
        """Desvio padrão dos retornos recentes."""
        if len(self.historico_retornos) < 2:
            return 1.0
        recentes = self.historico_retornos[-janela:]
        return float(np.std(recentes, ddof=1)) if len(recentes) > 1 else 1.0


class AdaptiveStrategyEngine:
    """Motor adaptativo de seleção/combinação de estratégias."""

    def __init__(self, estrategias: list[str], temperatura: float = 1.0):
        self.estrategias = {nome: EstrategiaContextual(nome) for nome in estrategias}
        self.temperatura = temperatura
        self.historico_decisoes: list[dict[str, Any]] = []

    def calcular_pesos(
        self, contexto: dict[str, Any], metodo: str = "softmax"
    ) -> dict[str, float]:
        """Calcula pesos para cada estratégia dado o contexto.

        Métodos: softmax (baseado em desempenho), igual (equal weight),
        bayesian (BMA simplificado).
        """
        nomes = list(self.estrategias.keys())
        if metodo == "igual":
            w = 1.0 / len(nomes)
            return {n: w for n in nomes}

        # Desempenho por contexto
        scores = {}
        for nome, est in self.estrategias.items():
            perf = est.desempenho_por_contexto(contexto)
            vol = est.volatilidade_retornos()
            # Score = desempenho / volatilidade (Sharpe-like)
            scores[nome] = perf / (vol + 1e-10)

        if metodo == "softmax":
            # Softmax com temperatura
            vals = np.array([scores[n] for n in nomes])
            vals = vals / self.temperatura
            vals = vals - np.max(vals)  # estabilidade numérica
            exp_vals = np.exp(vals)
            probs = exp_vals / np.sum(exp_vals)
            return {nomes[i]: float(probs[i]) for i in range(len(nomes))}

        elif metodo == "bayesian":
            # Bayesian Model Averaging simplificado
            # P(M_i | dados) ∝ P(dados | M_i) * P(M_i)
            # Usar desempenho recente como proxy de verossimilhança
            log_likelihoods = np.array([scores[n] for n in nomes])
            # Prior uniforme
            prior = np.ones(len(nomes)) / len(nomes)
            posterior = prior * np.exp(log_likelihoods - np.max(log_likelihoods))
            posterior = posterior / np.sum(posterior)
            return {nomes[i]: float(posterior[i]) for i in range(len(nomes))}

        return {n: 1.0 / len(nomes) for n in nomes}

    def selecionar_estrategia(
        self, contexto: dict[str, Any], metodo: str = "softmax"
    ) -> str:
        """Seleciona a melhor estratégia dado o contexto."""
        pesos = self.calcular_pesos(contexto, metodo)
        return max(pesos, key=pesos.get)

    def combinar_sinais(
        self, sinais: dict[str, int], contexto: dict[str, Any], metodo: str = "softmax"
    ) -> int:
        """Combina sinais de múltiplas estratégias usando pesos adaptativos.

        Retorna sinal combinado (-1, 0, +1).
        """
        pesos = self.calcular_pesos(contexto, metodo)
        score_combinado = sum(pesos[nome] * sinais.get(nome, 0) for nome in pesos)
        if score_combinado > 0.3:
            return 1
        elif score_combinado < -0.3:
            return -1
        return 0

    def decidir(
        self,
        sinais: dict[str, int],
        contexto: dict[str, Any],
        expectativa_minima: float = 0.0,
        metodo: str = "softmax",
    ) -> dict[str, Any]:
        """Decisão completa: selecionar, combinar, ou rejeitar.

        Retorna dicionário com:
        - acao: "operar", "aguardar", "rejeitar"
        - sinal: -1, 0, +1
        - estrategia_selecionada: nome
        - pesos: dict de pesos
        - motivo: explicação
        """
        pesos = self.calcular_pesos(contexto, metodo)
        estrategia_sel = max(pesos, key=pesos.get)
        sinal_comb = self.combinar_sinais(sinais, contexto, metodo)

        # Verificar se deve operar
        if sinal_comb == 0:
            decisao = {
                "acao": "aguardar",
                "sinal": 0,
                "estrategia_selecionada": estrategia_sel,
                "pesos": pesos,
                "motivo": "sinal_combinado_neutro",
            }
        else:
            # Verificar expectativa
            est = self.estrategias.get(estrategia_sel)
            perf = est.desempenho_por_contexto(contexto) if est else 0.0
            if perf < expectativa_minima:
                decisao = {
                    "acao": "rejeitar",
                    "sinal": 0,
                    "estrategia_selecionada": estrategia_sel,
                    "pesos": pesos,
                    "motivo": "expectativa_abaixo_do_minimo",
                }
            else:
                decisao = {
                    "acao": "operar",
                    "sinal": sinal_comb,
                    "estrategia_selecionada": estrategia_sel,
                    "pesos": pesos,
                    "motivo": "oportunidade_valida",
                }

        self.historico_decisoes.append(decisao)
        return decisao

    def registrar_resultado_estrategia(
        self, nome: str, retorno: float, contexto: dict[str, Any] | None = None
    ) -> None:
        if nome in self.estrategias:
            self.estrategias[nome].registrar_resultado(retorno, contexto)

    def resumo(self) -> dict[str, Any]:
        """Resumo do estado do motor adaptativo."""
        return {
            "n_estrategias": len(self.estrategias),
            "estrategias": list(self.estrategias.keys()),
            "n_decisoes": len(self.historico_decisoes),
            "decisoes_operar": sum(1 for d in self.historico_decisoes if d["acao"] == "operar"),
            "decisoes_aguardar": sum(1 for d in self.historico_decisoes if d["acao"] == "aguardar"),
            "decisoes_rejeitar": sum(1 for d in self.historico_decisoes if d["acao"] == "rejeitar"),
        }
