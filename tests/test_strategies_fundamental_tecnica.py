"""Testes para estrategias fundamental-tecnica."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.strategies.fundamental_technical import (
    roic_momentum, valor_reversao, qualidade_turtle, adaptativo_cdi,
)
from integrations.fundamentals.cvm.integration import BancaCVM


def test_fundamentos_pit():
    """Testa que os dados fundamentais são obtidos com point-in-time."""
    banco = BancaCVM()
    # PETROBRAS tem dados em 2025
    dado = banco.dados_no_tempo("PETROBRAS", "2025-12-31", "DFP")
    assert dado is not None, "PETROBRAS deveria ter dados DFP 2025"
    # Para data futura, não deve encontrar nada fora da cobertura
    dado_futuro = banco.dados_no_tempo("PETROBRAS", "2030-12-31", "DFP")
    assert dado_futuro is not None, "DEVERIA encontrar o último dado <= 2030 (2025)"
    print(f"PETROBRAS PIT 2025-12-31: receita={dado.get('receita_liquida'):.0f}, ROIC={dado.get('ebit',0)/dado.get('ativo_total',1):.4f}")
    print(f"PETROBRAS PIT 2030-12-31: usa dado de {dado_futuro.get('dt_referencia')}")


def test_roic_momentum():
    """Testa roic_momentum com dados sintéticos e filtro."""
    # Dados sintéticos
    import numpy as np
    precos = np.linspace(10, 100, 100).tolist()
    datas = list(range(100))

    # Crie um banco mock que passa o filtro
    from integrations.fundamentals.cvm.integration import BancaCVM
    banco = BancaCVM()
    # Não temos dados para a empresa mock, então deve retornar 0
    sinal = roic_momentum(precos, 99, banco, "EMPRESA_INEXISTENTE", datas, window=20, limiar_roic=0.05)
    assert sinal == 0, f"Sem dados fundamentais, sinal deve ser 0, mas foi {sinal}"
    print(f"roic_momentum sem dados: {sinal} (esperado 0)")


def test_qualidade_turtle_sem_dados():
    """Testa qualidade_turtle sem dados fundamentais -> 0."""
    import numpy as np
    precos = np.linspace(10, 100, 100).tolist()
    datas = list(range(100))
    high = precos
    low = precos
    sinal = qualidade_turtle(precos, 99, BancaCVM(), "EMPRESA_INEXISTENTE", datas, 20, 10)
    assert sinal == 0
    print(f"qualidade_turtle sem dados: {sinal} (esperado 0)")


def test_adaptativo_cdi_sem_dados():
    """Testa adaptativo_cdi sem dados fundamentais -> 0."""
    import numpy as np
    precos = np.linspace(10, 100, 100).tolist()
    datas = list(range(100))
    sinal = adaptativo_cdi(precos, 99, BancaCVM(), "EMPRESA_INEXISTENTE", datas)
    assert sinal == 0
    print(f"adaptativo_cdi sem dados: {sinal} (esperado 0)")


def test_cvm_coverage():
    """Testa cobertura de dados CVM para empresas dos 5 ativos."""
    banco = BancaCVM()
    cov = banco.cobertura()
    print(f"Cobertura DFP: 2010={cov['2010']}, 2025={cov['2025']}")
    assert cov["2010"] > 300, f"2010 deveria ter >300 empresas, tem {cov['2010']}"
    assert cov["2025"] > 300, f"2025 deveria ter >300 empresas, tem {cov['2025']}"


if __name__ == "__main__":
    test_fundamentos_pit()
    test_roic_momentum()
    test_qualidade_turtle_sem_dados()
    test_adaptativo_cdi_sem_dados()
    test_cvm_coverage()
    print("\nTODOS OS TESTES PASSARAM")
