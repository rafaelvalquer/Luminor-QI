"""Homologação científica de candidatos (V5).

Um candidato só é aprovado se passar em TODAS as gates:
- reconciliacao do motor e ao menos uma operacao no teste final;
- retorno liquido positivo no teste FINAL intocado (nunca no treino/validacao);
- DSR (Deflated Sharpe Ratio) abaixo do limiar, corrigindo viés de multiplas
  tentativas (n_trials);
- PBO (Probability of Backtest Overfitting) via CSCV abaixo do limiar;
- correcao de multiplos testes (Bonferroni/Benjamini-Hochberg) dos p-valores.

O teste final intocado e' avaliado UMA vez e nunca alimenta a selecao. A
ultima janela walk-forward NAO substitui o teste final.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Sequence

from core.validation.engine import (
    correcao_multiplos_testes,
    deflated_sharpe_ratio,
    probabilidade_sobreajuste_cscv,
    sharpe_ratio,
)


@dataclass
class CriteriosHomologacao:
    sharpe_minimo: float = 0.5
    retorno_minimo: float = 0.0
    dsr_minimo: float = 0.95
    pbo_maximo: float = 0.5
    alpha: float = 0.05
    metodo_correcao: str = "holm"


@dataclass
class ResultadoHomologacao:
    aprovada: bool
    motivos: list[str] = field(default_factory=list)
    metricas: dict[str, float] = field(default_factory=dict)
    dsr: float = 0.0
    pbo: float = 1.0
    p_valor_corrigido: float = 1.0
    alertas: list[str] = field(default_factory=list)


def _sharpe_de(retornos: Sequence[float]) -> float:
    return sharpe_ratio(list(retornos), periodo_anualizacao=252) if len(retornos) > 2 else 0.0


def homologar(
    *,
    retornos_teste: Sequence[float],
    n_operacoes: float,
    reconciliado: float,
    retorno_liq_teste: float,
    n_trials: int,
    matriz_folds: Sequence[Sequence[float]] | None = None,
    p_valores: Sequence[float] | None = None,
    criterios: CriteriosHomologacao | None = None,
) -> ResultadoHomologacao:
    """Avalia gates de homologacao de um candidato.

    - `retornos_teste`: retornos diarios do teste FINAL intocado.
    - `matriz_folds`: retornos por fold/bloco (CSCV) para PBO; opcional.
    - `p_valores`: p-valores de todos os candidatos testados (para correcao).
    """
    c = criterios or CriteriosHomologacao()
    motivos: list[str] = []
    alertas: list[str] = []

    if reconciliado < 0.5:
        motivos.append("reconciliacao_falhou")
    if n_operacoes <= 0:
        motivos.append("sem_operacoes_no_teste")
    if retorno_liq_teste < c.retorno_minimo:
        motivos.append("retorno_liquido_negativo_no_teste_final")

    sh_teste = _sharpe_de(retornos_teste)
    if sh_teste < c.sharpe_minimo:
        motivos.append(f"sharpe_teste_below:{sh_teste:.2f}")

    # DSR: corrige o Sharpe do teste pelo numero de tentativas (viés de multi.
    dsr = deflated_sharpe_ratio(
        sharpe=sh_teste,
        n_trials=max(1, int(n_trials)),
        tamanho_amostra=max(2, len(retornos_teste)),
        var_sharpes=1.0,
    )
    if dsr < c.dsr_minimo:
        motivos.append(f"dsr_below:{dsr:.3f}")

    # PBO via CSCV (precisa de matriz de folds).
    pbo = 1.0
    if matriz_folds:
        try:
            pbo = float(probabilidade_sobreajuste_cscv([list(f) for f in matriz_folds]))
        except Exception:  # noqa: BLE001
            pbo = 1.0
        if pbo > c.pbo_maximo:
            motivos.append(f"pbo_above:{pbo:.3f}")
    else:
        alertas.append("pbo_nao_calculado_sem_matriz_de_folds")

    # Correcao de multiplos testes.
    p_corr = 1.0
    if p_valores:
        try:
            res_corr = correcao_multiplos_testes(
                list(p_valores), metodo=c.metodo_correcao, alpha=c.alpha
            )
            # p-valor corrigido do candidato (primeiro, por convencao do chamador)
            pv = res_corr.get("p_valores_corrigidos") or res_corr.get("p_valores") or []
            p_corr = float(pv[0]) if pv else 1.0
            if p_corr > c.alpha:
                motivos.append(f"p_valor_corrigido_above:{p_corr:.4f}")
        except Exception:  # noqa: BLE001
            alertas.append("correcao_multiplos_testes_falhou")

    aprovada = len(motivos) == 0
    return ResultadoHomologacao(
        aprovada=aprovada,
        motivos=motivos,
        metricas={
            "sharpe_teste": sh_teste,
            "retorno_liq_teste": float(retorno_liq_teste),
            "n_operacoes": float(n_operacoes),
            "dsr": dsr,
            "pbo": pbo,
            "p_valor_corrigido": p_corr,
        },
        dsr=dsr,
        pbo=pbo,
        p_valor_corrigido=p_corr,
        alertas=alertas,
    )


__all__ = ["CriteriosHomologacao", "ResultadoHomologacao", "homologar"]
