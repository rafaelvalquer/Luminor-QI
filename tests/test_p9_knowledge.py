"""Testes do Knowledge Engine (P9)."""

from datetime import date

from core.knowledge_engine import KnowledgeEngine, RegistroResultado


def test_registro_estrategia_basico():
    """Registro de estratégia com identificação, tipo, ativo e setor."""
    engine = KnowledgeEngine()
    resultado = engine.registrar_estrategia(
        nome="SMA Crossover",
        descricao="Estratégia de cruzamento de médias móveis",
        tipo="sma_crossover",
        ativo="ITUB4",
        setor="Bancos",
    )
    assert isinstance(resultado, RegistroResultado)
    assert resultado.sucesso
    assert resultado.strategy_id.startswith("STRAT_")
    assert resultado.versao == 0


def test_registro_versao_com_parametros_e_regras():
    """Registro de versão com parâmetros, regras e métricas."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(
        nome="SMA Crossover",
        descricao="Estratégia de cruzamento de médias móveis",
        tipo="sma_crossover",
    )
    assert r1.sucesso

    r2 = engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"window_fast": 10, "window_slow": 30},
        regras={"entrada": "fast > slow", "saida": "fast < slow"},
        metricas={"sharpe": 1.5, "cagr": 12.0},
        data_criacao=date(2024, 1, 15),
        origem="backtest",
    )
    assert r2.sucesso
    assert r2.versao == 1


def test_versionamento_nao_sobrescreve():
    """Versões são imutáveis: registro de nova versão não sobrescreve a anterior."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="Test", descricao="T", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"a": 1},
        regras={"r": "x"},
        metricas={"sharpe": 1.0},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"a": 2},
        regras={"r": "y"},
        metricas={"sharpe": 2.0},
        data_criacao=date(2024, 1, 2),
        origem="bt",
    )
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record is not None
    assert len(record.versoes) == 2
    assert record.strategy.versao_atual == 2


def test_busca_versao_especifica():
    """Busca de versão específica por número."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"a": 1},
        regras={},
        metricas={},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"a": 2},
        regras={},
        metricas={},
        data_criacao=date(2024, 1, 2),
        origem="bt",
    )
    v = engine.buscar_versao(r1.strategy_id, 1)
    assert v is not None
    assert v.versao == 1
    assert v.parametros == {"a": 1}
    v2 = engine.buscar_versao(r1.strategy_id, 2)
    assert v2 is not None
    assert v2.parametros == {"a": 2}


def test_rastreabilidade_completa():
    """Cada entrada de conhecimento tem origem, versão, data e parâmetros."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={"w": 20},
        regras={"e": "sma > 20"},
        metricas={"sharpe": 1.2},
        data_criacao=date(2024, 1, 10),
        origem="backtest",
        dados_referencia={"periodo": "2024-01-01 a 2024-01-31", "fonte": "B3"},
    )
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record is not None
    assert len(record.conhecimento) >= 1
    entry = record.conhecimento[0]
    assert entry.strategy_id == r1.strategy_id
    assert entry.versao_id.startswith("VER")
    assert entry.tipo == "descoberta"
    assert entry.origem_dados == "backtest"
    versao = record.versoes[-1]
    assert versao.dados_referencia is not None
    assert versao.dados_referencia["fonte"] == "B3"


def test_registro_validacao_estatistica():
    """Registro de validação estatística para uma versão."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={},
        regras={},
        metricas={},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    record = engine.buscar_estrategia(r1.strategy_id)
    versao_id = record.versoes[-1].id
    r3 = engine.registrar_validacao(
        strategy_id=r1.strategy_id,
        versao_id=versao_id,
        metricas_validacao={"sharpe": 1.8, "max_dd": 5.0},
        origem_dados="walk_forward",
        periodo_inicio=date(2024, 1, 1),
        periodo_fim=date(2024, 3, 31),
    )
    assert r3.sucesso
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record is not None
    validacoes = [e for e in record.conhecimento if e.tipo == "validacao"]
    assert len(validacoes) == 1


def test_registro_rejeicao():
    """Registro de rejeição de uma versão."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={},
        regras={},
        metricas={"sharpe": 0.1},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    record = engine.buscar_estrategia(r1.strategy_id)
    versao_id = record.versoes[-1].id
    r3 = engine.registrar_rejeicao(
        strategy_id=r1.strategy_id,
        versao_id=versao_id,
        motivo="Sharpe abaixo do mínimo aceitável",
    )
    assert r3.sucesso
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record is not None
    rejeicoes = [e for e in record.conhecimento if e.tipo == "rejeicao"]
    assert len(rejeicoes) == 1


def test_promocao_estrategia():
    """Promoção de uma versão como ativa recomendada."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={},
        regras={},
        metricas={"sharpe": 2.0},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    # Obtém o version_id da versão recém-criada
    record = engine.buscar_estrategia(r1.strategy_id)
    versao_id = record.versoes[-1].id
    r3 = engine.promover_estrategia(
        strategy_id=r1.strategy_id,
        versao_id=versao_id,
        observacoes="Melhor versão do walk-forward",
    )
    assert r3.sucesso
    recomendada = engine.versao_recomendada(r1.strategy_id)
    assert recomendada is not None
    assert recomendada.versao == 1


def test_listar_estrategias():
    """Listagem de estratégias registradas."""
    engine = KnowledgeEngine()
    engine.registrar_estrategia(nome="A", descricao="D", tipo="sma")
    engine.registrar_estrategia(nome="B", descricao="D", tipo="momentum")
    todas = engine.listar_estrategias()
    assert len(todas) == 2


def test_filtrar_por_tipo():
    """Filtro de estratégias por tipo."""
    engine = KnowledgeEngine()
    engine.registrar_estrategia(nome="A", descricao="D", tipo="sma_crossover")
    engine.registrar_estrategia(nome="B", descricao="D", tipo="sma_crossover")
    engine.registrar_estrategia(nome="C", descricao="D", tipo="momentum")
    smas = engine.filtrar_por_tipo("sma_crossover")
    assert len(smas) == 2
    momentums = engine.filtrar_por_tipo("momentum")
    assert len(momentums) == 1


def test_filtrar_por_ativo():
    """Filtro de estratégias por ativo."""
    engine = KnowledgeEngine()
    engine.registrar_estrategia(nome="A", descricao="D", tipo="t", ativo="ITUB4")
    engine.registrar_estrategia(nome="B", descricao="D", tipo="t", ativo="PETR4")
    engine.registrar_estrategia(nome="C", descricao="D", tipo="t", ativo="ITUB4")
    itub = engine.filtrar_por_ativo("ITUB4")
    assert len(itub) == 2


def test_resumo_base_conhecimento():
    """Resumo da base de conhecimento com contagens e tipos."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="A", descricao="D", tipo="sma")
    engine.registrar_versao(
        strategy_id=r1.strategy_id,
        parametros={},
        regras={},
        metricas={},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    resumo = engine.resumo()
    assert resumo["total_estrategias"] >= 1
    assert "total_versoes" in resumo
    assert "total_entradas_conhecimento" in resumo
    assert "tipos" in resumo


def test_estrategia_nao_encontrada():
    """Registro de versão para estratégia inexistente falha."""
    engine = KnowledgeEngine()
    resultado = engine.registrar_versao(
        strategy_id="STRAT_9999",
        parametros={},
        regras={},
        metricas={},
        data_criacao=date(2024, 1, 1),
        origem="bt",
    )
    assert not resultado.sucesso
    assert "não encontrada" in resultado.mensagem


def test_definir_homologacao_exige_evidencias_para_homologado():
    """HOMOLOGADO exige evidências de validação."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    # Sem evidências → falha
    r2 = engine.definir_homologacao(r1.strategy_id, "HOMOLOGADO", evidencias=None)
    assert not r2.sucesso
    # Com evidências → sucesso
    r3 = engine.definir_homologacao(
        r1.strategy_id, "HOMOLOGADO", evidencias={"sharpe_oos": 1.5, "periodo": "2024"}
    )
    assert r3.sucesso
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record.strategy.estado_homologacao == "HOMOLOGADO"


def test_desativar_estrategia_com_criterios():
    """Desativação registra motivos e estado DESATIVADA."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    r2 = engine.desativar_estrategia(r1.strategy_id, ["sharpe_oos < minimo", "overfitting alto"])
    assert r2.sucesso
    record = engine.buscar_estrategia(r1.strategy_id)
    assert record.strategy.ativa is False
    assert record.strategy.estado_homologacao == "DESATIVADA"
    assert "sharpe_oos < minimo" in record.strategy.criterios_desativacao
    assert record.strategy.desativada_em is not None


def test_desativar_sem_motivos_falha():
    """Desativação sem motivos falha."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    r2 = engine.desativar_estrategia(r1.strategy_id, [])
    assert not r2.sucesso


def test_historico_alteracoes_registra_tudo():
    """Histórico de alterações registra homologação/desativação."""
    engine = KnowledgeEngine()
    r1 = engine.registrar_estrategia(nome="T", descricao="D", tipo="t")
    engine.definir_homologacao(r1.strategy_id, "VALIDADO", evidencias={"sharpe": 1.0})
    engine.desativar_estrategia(r1.strategy_id, ["piora"])
    record = engine.buscar_estrategia(r1.strategy_id)
    acoes = [h["acao"] for h in record.strategy.historico_alteracoes]
    assert "homologacao_VALIDADO" in acoes
    assert "desativacao" in acoes
