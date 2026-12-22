"""Testes de idempotencia no Knowledge Engine (V5: sem duplicados)."""

from datetime import date

from core.knowledge_engine.engine import KnowledgeEngine


def _engine_com_estrategia():
    ke = KnowledgeEngine()
    r = ke.registrar_estrategia("SMA 10/30", "Cruzamento de médias", "sma",
                               ativo="ITUB4", setor="Bancos")
    assert r.sucesso
    return ke, r.strategy_id


def test_registrar_estrategia_nao_duplica_por_identidade():
    ke, sid = _engine_com_estrategia()
    r2 = ke.registrar_estrategia("SMA 10/30", "Cruzamento de médias", "sma",
                                ativo="ITUB4", setor="Bancos")
    assert r2.sucesso
    assert r2.strategy_id == sid  # mesma estrategia, sem novo id
    assert len(ke.listar_estrategias()) == 1


def test_registrar_versao_nao_duplica_por_hash():
    ke, sid = _engine_com_estrategia()
    params = {"fast": 10, "slow": 30}
    metricas = {"sharpe": 1.2, "lucro_pct": 5.0}
    r1 = ke.registrar_versao(sid, params, {}, metricas, date(2026, 1, 1), "optuna")
    assert r1.sucesso
    assert r1.versao == 1
    # Repetir o mesmo conteudo -> sem nova versao
    r2 = ke.registrar_versao(sid, params, {}, metricas, date(2026, 1, 2), "optuna")
    assert r2.sucesso
    assert r2.versao == 1  # nao incrementou
    # Confere que nao ha duplicata por hash
    versoes_da_estrategia = list(_versoes(ke, sid))
    assert len(versoes_da_estrategia) == 1


def _versoes(ke, sid):
    # Acesso interno via listagem/detalhe se disponivel; usa resumo/buscar
    # Fallback: conta versoes pelo resumo/registry
    return ke._estrategias[sid].versoes


def test_registrar_versao_nova_cria_versao_distinta():
    ke, sid = _engine_com_estrategia()
    r1 = ke.registrar_versao(sid, {"fast": 10, "slow": 30}, {}, {"sharpe": 1.0},
                            date(2026, 1, 1), "optuna")
    r2 = ke.registrar_versao(sid, {"fast": 20, "slow": 50}, {}, {"sharpe": 1.5},
                            date(2026, 1, 2), "optuna")
    assert r1.versao == 1 and r2.versao == 2
    assert len(_versoes(ke, sid)) == 2
