"""Testes do gate científico (P5/21)."""
from core.research.gate_cientifico import EvidenciasExperimento, avaliar_gate


def _todas_ok():
    return EvidenciasExperimento(reconciliado=True, causalidade_ok=True,
        custos_aplicados=True, custos_presentes_relatorio=True, dados_validos=True,
        benchmark_correto=True, validacao_ok=True, rastreabilidade_ok=True)


def test_gate_aprova_com_todas():
    r = avaliar_gate(_todas_ok())
    assert r["codigo"] == "eligible"
    assert r["bloqueios"] == []


def test_gate_invalida_lookahead():
    ev = _todas_ok()
    ev.causalidade_ok = False
    r = avaliar_gate(ev)
    assert r["codigo"] == "invalido"
    assert "look_ahead_causalidade" in r["bloqueios"]


def test_gate_invalida_reconciliacao():
    ev = _todas_ok()
    ev.reconciliado = False
    r = avaliar_gate(ev)
    assert r["codigo"] == "invalido"
    assert "patrimonio_nao_reconciliado" in r["bloqueios"]


def test_gate_exploratorio_sem_validacao():
    ev = _todas_ok()
    ev.validacao_ok = False
    r = avaliar_gate(ev)
    assert r["codigo"] == "exploratorio"


def test_gate_inconclusivo_multiplos():
    ev = _todas_ok()
    ev.validacao_ok = False
    ev.benchmark_correto = False
    r = avaliar_gate(ev)
    assert r["codigo"] == "inconclusivo"
    assert "benchmark_incorreto_ou_ausente" in r["bloqueios"]
