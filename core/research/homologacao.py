"""Homologação científica de candidatos (V5).

Um candidato só é HOMOLOGADO se passar em TODAS as gates:
- reconciliacao do motor e ao menos uma operacao no teste FINAL intocado;
- retorno liquido positivo no teste FINAL intocado (nunca no treino/validacao);
- Sharpe do teste final acima do limiar minimo;
- DSR (Deflated Sharpe Ratio) calculado e acima do limiar, corrigindo viés
  de multiplas tentativas (n_trials);
- PBO (Probability of Backtest Overfitting) via CSCV calculado e abaixo do
  limiar; PBO NAO calculado (sem matriz de folds) resulta em REJEICAO;
- correcao de multiplos testes calculada e abaixo de alpha; NAO calculada
  (sem p_valores) resulta em REJEICAO.

O teste final intocado e' avaliado UMA vez e nunca alimenta a selecao. A
ultima janela walk-forward NAO substitui o teste final. Metricas de treinamento
NAO sao usadas para homologacao.

Estados formais do candidato:
- candidato: avaliado no treino (fitness definido) — ainda sem homologacao.
- aprovado_no_treino: passou nos filtros basicos de treino (reconciliacao,
  n_operacoes > 0).
- validado_oos: passou na validacao walk-forward / teste final intocado.
- rejeitado: falhou em algum gate de homologacao.
- homologado: passou em TODOS os gates (DSR, PBO, multi-test, retorno, n_ops).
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


class EstadoCandidato:
    """Estados formais do candidato no pipeline de homologacao."""

    CANDIDATO = "candidato"
    APROVADO_NO_TREINO = "aprovado_no_treino"
    VALIDADO_OOS = "validado_oos"
    REJEITADO = "rejeitado"
    HOMOLOGADO = "homologado"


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
    estado: str = EstadoCandidato.REJEITADO
    motivos: list[str] = field(default_factory=list)
    metricas: dict[str, float] = field(default_factory=dict)
    dsr: float | None = None
    pbo: float | None = None
    p_valor_corrigido: float | None = None
    alertas: list[str] = field(default_factory=list)
    usa_metricas_treino: bool = False


def _sharpe_de(retornos: Sequence[float], periodo_anualizacao: int = 252) -> float:
    return sharpe_ratio(list(retornos), periodo_anualizacao=periodo_anualizacao) if len(retornos) > 2 else 0.0


def homologar(
    *,
    retornos_teste: Sequence[float],
    n_operacoes: float,
    reconciliado: float,
    retorno_liq_teste: float,
    n_trials: int,
    matriz_folds: Sequence[Sequence[float]] | None = None,
    p_valores: Sequence[float] | None = None,
    p_valor_candidato: float | None = None,
    var_sharpes: float = 1.0,
    criterios: CriteriosHomologacao | None = None,
    usa_metricas_treino: bool = False,
) -> ResultadoHomologacao:
    """Avalia gates de homologacao de um candidato no teste FINAL intocado.

    Rejeita quando PBO, DSR ou correcao de multiplos testes estao ausentes,
    invalidos ou nao calculados. Nunca homologa com metricas de treinamento.
    """
    c = criterios or CriteriosHomologacao()
    motivos: list[str] = []
    alertas: list[str] = []

    # --- Regra 0: nunca homologar com metricas de treinamento ---
    if usa_metricas_treino:
        motivos.append("metricas_de_treino_nao_sao_elegiveis_para_homologacao")
        return ResultadoHomologacao(
            aprovada=False,
            estado=EstadoCandidato.REJEITADO,
            motivos=motivos,
            usa_metricas_treino=True,
        )

    # --- Regra 1: reconciliacao do motor ---
    if reconciliado is None or reconciliado < 0.5:
        motivos.append("reconciliacao_falhou")
    # --- Regra 2: ao menos uma operacao no teste final ---
    if n_operacoes is None or n_operacoes <= 0:
        motivos.append("sem_operacoes_no_teste_final")
    # --- Regra 3: retorno liquido positivo no teste final ---
    if retorno_liq_teste is None or retorno_liq_teste < c.retorno_minimo:
        motivos.append("retorno_liquido_negativo_no_teste_final")

    # --- Regra 4: Sharpe do teste final acima do limiar ---
    sh_teste = _sharpe_de(list(retornos_teste))
    if sh_teste < c.sharpe_minimo:
        motivos.append(f"sharpe_teste_below:{sh_teste:.2f}")

    # --- Regra 5: DSR calculado e acima do limiar ---
    if n_trials is None or n_trials < 1:
        n_trials = 1
    dsr = deflated_sharpe_ratio(
        sharpe=sh_teste,
        n_trials=int(n_trials),
        tamanho_amostra=max(2, len(retornos_teste)),
        var_sharpes=var_sharpes,
    )
    if dsr is None or dsr < c.dsr_minimo:
        motivos.append(f"dsr_below:{dsr:.3f}" if dsr is not None else "dsr_nao_calculado")

    # --- Regra 6: PBO via CSCV calculado e abaixo do limiar ---
    pbo: float | None = None
    if matriz_folds is None or len(matriz_folds) == 0:
        motivos.append("pbo_nao_calculado_sem_matriz_de_folds")
    else:
        try:
            pbo = float(probabilidade_sobreajuste_cscv([list(f) for f in matriz_folds]))
        except Exception:  # noqa: BLE001
            pbo = None
        if pbo is None:
            motivos.append("pbo_falhou_no_calculo")
        elif pbo > c.pbo_maximo:
            motivos.append(f"pbo_above:{pbo:.3f}")

    # --- Regra 7: correcao de multiplos testes calculada e abaixo de alpha ---
    p_corr: float | None = None
    # p-valor do candidato avaliado (associado corretamente, nao o primeiro da
    # lista). Se ausente, cai para o minimo da lista (legado, com alerta).
    pv_cand = p_valor_candidato
    if pv_cand is None and p_valores is not None and len(p_valores) > 0:
        pv_cand = min(p_valores)
        alertas.append("p_valor_candidato_ausente_usando_minimo_da_lista")
    lista_p = list(p_valores) if p_valores is not None else []
    if pv_cand is None or not lista_p:
        motivos.append("correcao_multiplos_testes_nao_calculada_sem_p_valores")
    else:
        try:
            res_corr = correcao_multiplos_testes(lista_p, metodo=c.metodo_correcao, alpha=c.alpha)
            ajustados = res_corr.get("p_valores_ajustados") or res_corr.get("p_valores") or []
            # Associa o ajustado ao candidato: encontra o indice do p-valor
            # mais proximo na lista original.
            idx = min(range(len(lista_p)), key=lambda i: abs(lista_p[i] - pv_cand))
            if ajustados and idx < len(ajustados):
                p_corr = float(ajustados[idx])
            else:
                p_corr = None
            if p_corr is None:
                motivos.append("p_valor_corrigido_nao_disponivel")
            elif p_corr > c.alpha:
                motivos.append(f"p_valor_corrigido_above:{p_corr:.4f}")
        except Exception:  # noqa: BLE001
            motivos.append("correcao_multiplos_testes_falhou")

    # Estado formal: se passou em tudo -> homologado, senao -> rejeitado.
    aprovada = len(motivos) == 0
    estado = EstadoCandidato.HOMOLOGADO if aprovada else EstadoCandidato.REJEITADO

    return ResultadoHomologacao(
        aprovada=aprovada,
        estado=estado,
        motivos=motivos,
        metricas={
            "sharpe_teste": sh_teste,
            "retorno_liq_teste": float(retorno_liq_teste) if retorno_liq_teste is not None else 0.0,
            "n_operacoes": float(n_operacoes) if n_operacoes is not None else 0.0,
            "dsr": dsr if dsr is not None else 0.0,
            "pbo": pbo if pbo is not None else 0.0,
            "p_valor_corrigido": p_corr if p_corr is not None else 1.0,
        },
        dsr=dsr,
        pbo=pbo,
        p_valor_corrigido=p_corr,
        alertas=alertas,
        usa_metricas_treino=False,
    )


__all__ = [
    "EstadoCandidato",
    "CriteriosHomologacao",
    "ResultadoHomologacao",
    "homologar",
]
