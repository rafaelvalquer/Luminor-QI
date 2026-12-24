"""Teste de correção para múltiplas hipóteses (V6.2 ETAPA 4 item 12).

Compara Holm-Bonferroni e Benjamini-Hochberg próprios com statsmodels
multipletests, sobre p-valores sintéticos (nulos e alternativos).
"""
import numpy as np
import pytest

from core.research.validacao_avancada import holm_bonferroni, benjamini_hochberg


def test_holm_igual_statsmodels():
    from statsmodels.stats.multitest import multipletests
    rng = np.random.default_rng(0)
    p = np.clip(rng.random(200) * 0.05, 0, 1)  # muitos nulos, alguns alternativos
    p[::7] = 0.001
    meu = np.array(holm_bonferroni(p))
    ref = multipletests(p, method="holm")[1]
    assert np.allclose(meu, ref, atol=1e-12)


def test_bh_igual_statsmodels():
    from statsmodels.stats.multitest import multipletests
    rng = np.random.default_rng(1)
    p = np.clip(rng.random(200) * 0.05, 0, 1)
    p[::5] = 0.01
    meu = np.array(benjamini_hochberg(p))
    ref = multipletests(p, method="fdr_bh")[1]
    assert np.allclose(meu, ref, atol=1e-12)


def test_bh_rejeita_menos_ou_igual_holm():
    from statsmodels.stats.multitest import multipletests
    rng = np.random.default_rng(2)
    p = np.clip(rng.random(500) * 0.1, 0, 1)
    p[::11] = 0.005
    rej_holm = sum(multipletests(p, method="holm")[0])
    rej_bh = sum(multipletests(p, method="fdr_bh")[0])
    assert rej_bh >= rej_holm


def test_universo_documentado():
    """O universo inclui todas as execuções (não só vencedores).

    Verifica que a função aceita o vetor completo e não filtra.
    """
    p = [0.001, 0.2, 0.3, 0.5]
    adj = holm_bonferroni(p)
    assert len(adj) == len(p)
    assert adj[0] == pytest.approx(0.004)  # 4*0.001
