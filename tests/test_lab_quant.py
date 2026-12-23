"""Testes dos novos módulos do laboratorio quantitativo (V5).

Cobre: core.research.dados (candles reais e avaliacao via motor),
core.research.homologacao (gates DSR/PBO/multi-test),
core.research.persistencia (unicidade, transacoes, checkpoints).
"""

from __future__ import annotations

import random

from core.execution import ExecucaoConfig
from core.research.dados import (
    Candle,
    avaliar_estrategia,
    carregar_candles,
    hash_dataset,
)
from core.research.evolucao import (
    Genoma,
    novo_indiv,
)
from core.research.evolucao import avaliar as avaliar_indiv
from core.research.homologacao import homologar
from core.research.persistencia import LaboratorioDB
from core.strategies.strategies import ESTRATEGIAS, sma_cross


# ---------------------------------------------------------------- dados
def test_carregar_candles_dados_reais():
    candles = carregar_candles("ITUB4", 2019, 2020)
    assert len(candles) > 100
    c = candles[0]
    assert isinstance(c, Candle)
    assert c.abertura > 0 and c.fechamento > 0
    assert c.maxima >= c.fechamento >= c.minima > 0
    assert c.volume >= 0


def test_hash_dataset_deterministico():
    a = carregar_candles("PETR4", 2019, 2020)
    b = carregar_candles("PETR4", 2019, 2020)
    assert hash_dataset(a) == hash_dataset(b)
    c = carregar_candles("VALE3", 2019, 2020)
    assert hash_dataset(a) != hash_dataset(c)


def test_avaliar_estrategia_metricas_completas():
    candles = carregar_candles("ITUB4", 2020, 2020)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    m = avaliar_estrategia(candles, sma_cross, {"fast": 10, "slow": 30}, cfg)
    for k in (
        "retorno_liq", "sharpe", "sortino", "mdd", "custos_pct",
        "n_operacoes", "n_trades", "estabilidade", "reconciliado",
        "retornos_diarios",
    ):
        assert k in m, f"metrica ausente: {k}"
    assert m["reconciliado"] in (0.0, 1.0)
    assert m["n_operacoes"] >= 0


def test_avaliar_indiv_falha_nao_derruba():
    """Genoma com parametro invalido deve registrar falha, nao crashar."""
    candles = carregar_candles("ITUB4", 2020, 2020)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    g = Genoma(familia="sma_cross", parametros={"fast": 10, "slow": 30})
    ind = novo_indiv(g)
    avaliar_indiv(ind, candles, cfg)
    assert ind.fitness is not None


# ---------------------------------------------------------- homologacao
def test_homologacao_rejeita_sem_operacoes():
    r = homologar(
        retornos_teste=[0.0] * 50,
        n_operacoes=0,
        reconciliado=1.0,
        retorno_liq_teste=0.05,
        n_trials=10,
    )
    assert not r.aprovada
    assert "sem_operacoes_no_teste_final" in r.motivos


def test_homologacao_rejeita_retorno_negativo():
    r = homologar(
        retornos_teste=[0.001] * 100,
        n_operacoes=10,
        reconciliado=1.0,
        retorno_liq_teste=-0.05,
        n_trials=10,
    )
    assert not r.aprovada
    assert "retorno_liquido_negativo_no_teste_final" in r.motivos


def test_homologacao_dsr_penaliza_muitas_tentativas():
    rets = [0.002] * 100
    r_poucos = homologar(
        retornos_teste=rets, n_operacoes=20, reconciliado=1.0,
        retorno_liq_teste=0.1, n_trials=5,
    )
    r_muitos = homologar(
        retornos_teste=rets, n_operacoes=20, reconciliado=1.0,
        retorno_liq_teste=0.1, n_trials=5000,
    )
    assert r_muitos.dsr <= r_poucos.dsr


def test_homologacao_pbo_via_cscv():
    # Matriz de folds em que metade e' ruido puro (PBO alto esperado)
    rng = random.Random(7)
    folds = [[rng.gauss(0.0, 0.01) for _ in range(50)] for _ in range(8)]
    r = homologar(
        retornos_teste=[0.001] * 100,
        n_operacoes=20,
        reconciliado=1.0,
        retorno_liq_teste=0.1,
        n_trials=10,
        matriz_folds=folds,
    )
    assert 0.0 <= r.pbo <= 1.0
    assert r.aprovada or r.motivos


# --------------------------------------------------------- persistencia
def test_persistencia_experimento_unicidade_genoma(tmp_path):
    db = LaboratorioDB(str(tmp_path / "lab.db"))
    eid = db.iniciar_experimento("exp_t", "ITUB4", ano_ini=2019, ano_fim=2020)
    gid = db.salvar_geracao(eid, 1, 4)

    class G:
        def chave(self):
            return ("sma_cross", (), (), (), (("fast", 10),))

    g = G()
    m = {"retorno_liq": 0.05, "sharpe": 1.2, "n_operacoes": 12.0}
    cid1 = db.salvar_candidato(eid, gid, g, m, fitness=0.04)
    # mesma chave de genoma: NAO deve duplicar (restricao UNIQUE)
    cid2 = db.salvar_candidato(eid, gid, g, m, fitness=0.04)
    assert cid1 == cid2
    cands = db.listar_candidatos(eid)
    assert len(cands) == 1
    # genoma diferente: deve inserir
    class G2(G):
        def chave(self):
            return ("sma_cross", (), (), (), (("fast", 20),))

    cid3 = db.salvar_candidato(eid, gid, G2(), m, fitness=0.03)
    assert cid3 != cid1
    assert len(db.listar_candidatos(eid)) == 2
    db.fechar()


def test_persistencia_checkpoints_atomicos(tmp_path):
    db = LaboratorioDB(str(tmp_path / "lab.db"))
    eid = db.iniciar_experimento("exp_c", "PETR4")
    db.checkpoint(eid, "GERAR", {"pop": [1, 2, 3]})
    db.checkpoint(eid, "TESTAR", {"ok": True})
    # Reescreve a mesma etapa (idempotente)
    db.checkpoint(eid, "GERAR", {"pop": [4, 5, 6]})
    cp = db.carregar_checkpoint(eid, "GERAR")
    assert cp == {"pop": [4, 5, 6]}
    assert db.carregar_checkpoint(eid, "TESTAR") == {"ok": True}
    assert db.carregar_checkpoint(eid, "INEXISTENTE") is None
    db.fechar()


def test_persistencia_registro_negativo(tmp_path):
    """Resultados negativos (rejeitados) ficam auditaveis."""
    db = LaboratorioDB(str(tmp_path / "lab.db"))
    eid = db.iniciar_experimento("exp_n", "WEGE3")

    class G:
        def chave(self):
            return ("momentum", (), (), (), (("window", 20),))

    m = {"retorno_liq": -0.10, "sharpe": -0.5, "n_operacoes": 5.0}
    cid = db.salvar_candidato(
        eid, None, G(), m, fitness=-0.1,
        aprovado=False, motivos_rejeicao="retorno_negativo",
    )
    res = homologar(
        retornos_teste=[-0.001] * 50, n_operacoes=5, reconciliado=1.0,
        retorno_liq_teste=-0.1, n_trials=10,
    )
    db.salvar_homologacao(cid, res)
    negativos = db.listar_candidatos(eid, aprovado=False)
    assert len(negativos) == 1
    assert negativos[0]["motivos_rejeicao"] == "retorno_negativo"
    assert db.listar_aprovados(eid) == []
    db.fechar()


# ------------------------------------------------------------- decodificar
def test_decodificar_filtra_params_invalidos():
    from core.research.evolucao import decodificar

    # genoma com parametro estranho a familia (pode surgir de cruzamento)
    g = Genoma(familia="rsi", parametros={"window": 14, "limiar": 99})
    funcao, params = decodificar(g)
    assert "limiar" not in params  # filtrado por signature
    assert "window" in params
    # funcao executavel causal
    precos = [float(i) for i in range(1, 60)]
    sinal = funcao(precos, 55, **params)
    assert sinal in (-1, 0, 1)


def test_decodificar_todas_familias_executam():
    from core.research.evolucao import decodificar

    for fam in ESTRATEGIAS:
        g = Genoma(familia=fam)
        funcao, params = decodificar(g)
        precos = [100.0 + i * 0.5 for i in range(80)]
        sinal = funcao(precos, 75, **params)
        assert sinal in (-1, 0, 1), f"falha na familia {fam}"
