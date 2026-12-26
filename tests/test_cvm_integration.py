"""Testes para integração CVM point-in-time."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from integrations.fundamentals.cvm.integration import BancaCVM, buscar_fundamental


def test_banco_cvm():
    banco = BancaCVM()
    # Testar cobertura
    cov = banco.cobertura()
    print("Cobertura DFP:", cov)
    assert "2025" in cov and cov["2025"] > 0
    assert "2010" in cov and cov["2010"] > 0
    # Testar empresas disponiveis
    emps = banco.empresas_disponiveis("DFP")
    print(f"Empresas DFP: {len(emps)}")
    assert len(emps) > 300
    # Testar busca ponto no tempo
    dado = banco.dados_no_tempo("PETROBRAS", "2025-12-31", "DFP")
    assert dado is not None, "PETROBRAS deveria ter dados em 2025"
    print(f"PETROBRAS 2025: receita={dado.get('receita_liquida')}, lucro={dado.get('lucro_liquido')}")
    # Testar buscar_fundamental
    fund = buscar_fundamental(banco, "PETROBRAS", "2025-12-31", "DFP")
    assert fund is not None
    print(f"DadoFundamental: ROE={fund.roe:.4f}, ROEA={fund.roa:.4f}")
    print("OK")


if __name__ == "__main__":
    test_banco_cvm()
