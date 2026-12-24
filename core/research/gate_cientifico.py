"""V7.2 — Gate científico obrigatório (P5/21).

Impede homologação quando houver falha de causalidade, contabilidade, dados,
benchmark, custos, validação ou rastreabilidade. Classifica o experimento em:
INVÁLIDO, EXPLORATÓRIO COM LIMITAÇÕES, INCONCLUSIVO ou ELIGELIST_HOMOLOGACAO
(as demais classes são definidas pelo plano: PROMISSORA/HOMOLOGADA apenas com
evidência integral independente).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class EvidenciasExperimento:
    reconciliado: bool = False
    causalidade_ok: bool = False          # execução lag/corrigida (sem look-ahead)
    custos_aplicados: bool = False
    dados_validos: bool = False           # integridade/eventos/proventos tratados
    benchmark_correto: bool = False
    validacao_ok: bool = False            # DSR/CSCV/PBO/bootstrap/temporal OK
    rastreabilidade_ok: bool = False      # hash/commit/seed/periodo registrados
    custos_presentes_relatorio: bool = False
    bloqueios: list[str] = field(default_factory=list)


CLASSIFICACAO = {
    "invalido": "INVÁLIDO",
    "exploratorio": "EXPLORATÓRIO COM LIMITAÇÕES",
    "inconclusivo": "INCONCLUSIVO",
    "eligible": "ELIGELIST_HOMOLOGACAO (requer evidência independente/adicional)",
}


def avaliar_gate(ev: EvidenciasExperimento) -> dict:
    """Retorna classificacao e bloqueios. Só ELIGELIST com TODAS True."""
    bloqueios = list(ev.bloqueios)
    if not ev.reconciliado:
        bloqueios.append("patrimonio_nao_reconciliado")
    if not ev.causalidade_ok:
        bloqueios.append("look_ahead_causalidade")
    if not ev.custos_aplicados or not ev.custos_presentes_relatorio:
        bloqueios.append("custos_ausentes_ou_nao_reportados")
    if not ev.dados_validos:
        bloqueios.append("dados_invalidos_ou_eventos_nao_tratados")
    if not ev.benchmark_correto:
        bloqueios.append("benchmark_incorreto_ou_ausente")
    if not ev.validacao_ok:
        bloqueios.append("validacao_estatistica_falhou")
    if not ev.rastreabilidade_ok:
        bloqueios.append("sem_rastreabilidade")

    if bloqueios:
        criticos = {"patrimonio_nao_reconciliado", "look_ahead_causalidade",
                    "dados_invalidos_ou_eventos_nao_tratados"}
        if any(b in criticos for b in bloqueios):
            cls = "invalido"
        elif "benchmark_incorreto_ou_ausente" in bloqueios:
            cls = "inconclusivo"
        else:
            # faltou validação (ou custos/rastreabilidade) mas benchmark ok -> exploratório
            cls = "exploratorio"
    else:
        cls = "eligible"
    return {"classificacao": CLASSIFICACAO[cls], "codigo": cls,
            "bloqueios": bloqueios, "evidencias": ev.__dict__}
