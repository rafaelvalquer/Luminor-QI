"""Testes para pesquisa historica 1986-1999."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
from scripts.pesquisa_historica_1986_1999 import _candles_do_parquet, _run, TICKERS_HISTORICOS


def test_candles_1986():
    """Testa carregamento de candles 1986 para ticker historic."""
    candles = _candles_do_parquet("BBD 4", 1986)
    assert len(candles) > 100, f"1986 BBD 4 deveria ter >100 candles, got {len(candles)}"
    # Verifica que os candles têm precos validos
    for c in candles[:5]:
        assert c["fechamento"] > 0, f"preco invalido: {c}"
        assert c["data"] is not None
    print(f"1986 BBD 4: {len(candles)} candles, {candles[0]['data']}..{candles[-1]['data']}")


def test_candles_1999():
    """Testa carregamento de candles 1999 para ticker moderno."""
    candles = _candles_do_parquet("CBEE3", 1999)
    assert len(candles) > 50, f"1999 CBEE3 deveria ter >50 candles, got {len(candles)}"
    print(f"1999 CBEE3: {len(candles)} candles")


def test_run_sma_1986():
    """Testa execucao SMA 10/30 em 1986."""
    candles = _candles_do_parquet("BBD 4", 1986)
    if len(candles) < 40:
        print("Dados insuficientes para teste 1986")
        return
    r = _run(candles, 10, 30, 1_000_000.0)
    assert "erro" not in r, f"Erro: {r.get('erro')}"
    assert r["reconciliado"], f"Nao reconciliado: {r}"
    assert r["n_candles"] == len(candles)
    print(f"1986 BBD 4 SMA 10/30: lucro%={r['lucro_pct']:.2f} ops={r['num_operacoes']} rec={r['reconciliado']}")


def test_run_sma_1999():
    """Testa execucao SMA 10/30 em 1999."""
    candles = _candles_do_parquet("CBEE3", 1999)
    if len(candles) < 40:
        print("Dados insuficientes para teste 1999")
        return
    r = _run(candles, 10, 30, 1_000_000.0)
    assert "erro" not in r, f"Erro: {r.get('erro')}"
    assert r["reconciliado"], f"Nao reconciliado: {r}"
    print(f"1999 CBEE3 SMA 10/30: lucro%={r['lucro_pct']:.2f} ops={r['num_operacoes']} rec={r['reconciliado']}")


def test_tickers_historicos():
    """Testa a lista de tickers historicos."""
    assert "PET 2" in TICKERS_HISTORICOS
    assert "ITA 4" in TICKERS_HISTORICOS
    assert "VAL 2" in TICKERS_HISTORICOS
    assert "BBD 4" in TICKERS_HISTORICOS
    print(f"Tickers historicos: {len(TICKERS_HISTORICOS)} definidos")


if __name__ == "__main__":
    test_tickers_historicos()
    test_candles_1986()
    test_candles_1999()
    test_run_sma_1986()
    test_run_sma_1999()
    print("\nTODOS OS TESTES PASSARAM")
