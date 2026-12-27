"""Testes para IPCA 1986-1994 (BCB SGS 433)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
from integrations.economic_data.ipca import baixar_inflacao_ipca, inflacao_acumulada


def test_ipca_1986_1994():
    """Testa download e capitalizacao de IPCA 1986-1994."""
    ini, fim = date(1986, 1, 1), date(1994, 12, 31)
    res = baixar_inflacao_ipca(ini, fim)
    assert res.estado == "IMPORTADO", f"Estado: {res.estado} - {res.erro}"
    assert len(res.registros) > 0, "Deveria haver 108 meses"
    # 1986-1994 tem 9 anos * 12 meses = 108
    assert len(res.registros) == 108, f"Esperado 108 meses, got {len(res.registros)}"
    # Primeiro registro deve ser 1986-01
    assert res.registros[0]["data"] == "1986-01-01"
    # Ultimo deve ser 1994-12
    assert res.registros[-1]["data"] == "1994-12-01"
    # Inflacao acumulada deve ser enorme (hiperinflacao) mas finita
    total, n = inflacao_acumulada(ini, fim)
    assert n == 108
    assert total > 1e8, f"Inflacao acumulada deveria ser > 10^8%, got {total}"
    assert total != float("inf")
    print(f"IPCA 1986-1994: {len(res.registros)} meses, acumulado={total:.2e}%")
    print("OK")


def test_ipca_periodo_curto():
    """Testa periodo curto (1 mes)."""
    res = baixar_inflacao_ipca(date(2020, 1, 1), date(2020, 1, 31))
    assert res.estado == "IMPORTADO"
    assert len(res.registros) == 1
    total, n = inflacao_acumulada(date(2020, 1, 1), date(2020, 1, 31))
    assert n == 1
    # IPCA jan/2020 foi ~0.37%
    assert 0.0 < total < 0.01, f"IPCA 1 mes deveria ser ~0,37%, got {total}"
    print(f"IPCA 2020-01: {total:.4%}")
    print("OK")


if __name__ == "__main__":
    test_ipca_1986_1994()
    test_ipca_periodo_curto()
    print("\nTODOS OS TESTES PASSARAM")
