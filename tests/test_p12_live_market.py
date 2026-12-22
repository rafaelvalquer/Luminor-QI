"""Testes do Live Market Data Engine (P12)."""

from datetime import datetime

from core.live_market import (
    FonteStubSynthetica,
    LiveMarketEngine,
    SnapshotLive,
    _hash_snapshot,
)


def _snap(ticker="A", ts=None, fech=100.0, abertura=None, maxima=None, minima=None, volume=1000.0):
    ts = ts or datetime(2024, 1, 2, 10, 0)
    abertura = abertura if abertura is not None else fech
    maxima = maxima if maxima is not None else max(abertura, fech)
    minima = minima if minima is not None else min(abertura, fech)
    return SnapshotLive(
        ticker=ticker,
        timestamp=ts,
        abertura=abertura,
        maxima=maxima,
        minima=minima,
        fechamento=fech,
        volume=volume,
        volume_financeiro=fech * volume,
        origem="stub",
        eh_sintetico=True,
        data_referencia=ts,
    )


def test_atualiza_e_versiona():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 3, 12, 0))
    ts1 = datetime(2024, 1, 2, 10, 0)
    ts2 = datetime(2024, 1, 2, 11, 0)
    r1 = engine.atualizar("A", _snap(ts=ts1, fech=100.0), agora=datetime(2024, 1, 3, 12, 0))
    assert r1.atualizado
    assert r1.snapshot.versao == 1
    r2 = engine.atualizar("A", _snap(ts=ts2, fech=101.0), agora=datetime(2024, 1, 3, 12, 0))
    assert r2.atualizado
    assert r2.snapshot.versao == 2


def test_duplicado_nao_atualiza():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 3, 12, 0))
    ts = datetime(2024, 1, 2, 10, 0)
    s = _snap(ts=ts, fech=100.0)
    engine.atualizar("A", s, agora=datetime(2024, 1, 3, 12, 0))
    # Mesmo conteúdo → deduplicado
    r = engine.atualizar("A", _snap(ts=ts, fech=100.0), agora=datetime(2024, 1, 3, 12, 0))
    assert not r.atualizado
    assert r.motivo == "duplicado"


def test_nao_regride_timestamp():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 3, 12, 0))
    engine.atualizar(
        "A", _snap(ts=datetime(2024, 1, 2, 11, 0), fech=101.0), agora=datetime(2024, 1, 3, 12, 0)
    )
    # Timestamp mais antigo → rejeita (regressão)
    r = engine.atualizar(
        "A", _snap(ts=datetime(2024, 1, 2, 10, 0), fech=99.0), agora=datetime(2024, 1, 3, 12, 0)
    )
    assert not r.atualizado
    assert r.motivo == "regressao"


def test_rejeita_timestamp_no_futuro():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 3, 12, 0))
    # Timestamp após o agora → futuro
    r = engine.atualizar(
        "A", _snap(ts=datetime(2024, 1, 4, 10, 0), fech=100.0), agora=datetime(2024, 1, 3, 12, 0)
    )
    assert not r.atualizado
    assert r.motivo == "timestamp_no_futuro"


def test_rejeita_divulgacao_posterior_pit():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 3, 12, 0))
    s = _snap(ts=datetime(2024, 1, 2, 10, 0), fech=100.0)
    s.data_divulgacao = datetime(
        2024, 1, 2, 15, 0
    )  # divulga depois do timestamp? não: 15>10 mesmo dia
    # Para PIT, divulgação posterior ao timestamp deve bloquear
    s.data_divulgacao = datetime(2024, 1, 3, 0, 0)  # > timestamp
    r = engine.atualizar("A", s, agora=datetime(2024, 1, 3, 12, 0))
    assert not r.atualizado
    assert r.motivo == "divulgacao_posterior"


def test_hash_conteudo_deterministico():
    s1 = _snap(ts=datetime(2024, 1, 2, 10, 0), fech=100.0)
    s2 = _snap(ts=datetime(2024, 1, 2, 10, 0), fech=100.0)
    assert _hash_snapshot(s1) == _hash_snapshot(s2)
    s3 = _snap(ts=datetime(2024, 1, 2, 10, 0), fech=101.0)
    assert _hash_snapshot(s1) != _hash_snapshot(s3)


def test_status_gap_e_outlier():
    engine = LiveMarketEngine(
        agora=datetime(2024, 1, 10, 12, 0), max_gap_dias=3, limite_outlier=0.05
    )
    # Snapshot antigo (gap > 3 dias) e grande amplitude (outlier)
    s = _snap(
        ts=datetime(2024, 1, 1, 10, 0),
        fech=100.0,
        abertura=100.0,
        maxima=130.0,
        minima=70.0,  # amplitude 60% > 5%
    )
    engine.atualizar("A", s, agora=datetime(2024, 1, 10, 12, 0))
    st = engine.status("A", agora=datetime(2024, 1, 10, 12, 0))
    assert st.has_snapshot
    assert st.gap_dias is not None and st.gap_dias > 3
    assert st.outlier is True


def test_fonte_sintetica_marcada():
    fonte = FonteStubSynthetica(seed=1)
    engine = LiveMarketEngine(fonte=fonte, agora=datetime(2024, 1, 2, 12, 0))
    # A fonte stub não tem dado até gerar; testamos gerar via fonte.obter_ultimo depois
    # Para o teste, geramos um snapshot sintético manualmente via fonte
    engine.atualizar_da_fonte("A", agora=datetime(2024, 1, 2, 12, 0))
    snap = fonte.gerar_proximo("A", datetime(2024, 1, 2, 11, 0))
    assert snap.eh_sintetico is True
    r2 = engine.atualizar("A", snap, agora=datetime(2024, 1, 2, 12, 0))
    assert r2.atualizado
    st = engine.status("A", agora=datetime(2024, 1, 2, 12, 0))
    assert st.eh_sintetico is True


def test_sem_fonte_falha():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 2, 12, 0))
    r = engine.atualizar_da_fonte("A", agora=datetime(2024, 1, 2, 12, 0))
    assert not r.atualizado
    assert r.motivo == "sem_fonte"


def test_sem_dado_na_fonte():
    fonte = FonteStubSynthetica(seed=1)
    engine = LiveMarketEngine(fonte=fonte, agora=datetime(2024, 1, 2, 12, 0))
    # fonte não tem dado para "B"
    r = engine.atualizar_da_fonte("B", agora=datetime(2024, 1, 2, 12, 0))
    assert not r.atualizado
    assert r.motivo == "sem_dado_na_fonte"


def test_listar_status():
    engine = LiveMarketEngine(agora=datetime(2024, 1, 2, 12, 0))
    engine.atualizar(
        "A",
        _snap(ticker="A", ts=datetime(2024, 1, 2, 10, 0), fech=100.0),
        agora=datetime(2024, 1, 2, 12, 0),
    )
    engine.atualizar(
        "B",
        _snap(ticker="B", ts=datetime(2024, 1, 2, 10, 0), fech=200.0),
        agora=datetime(2024, 1, 2, 12, 0),
    )
    status = engine.listar_status(agora=datetime(2024, 1, 2, 12, 0))
    tickers = {s.ticker for s in status}
    assert tickers == {"A", "B"}
