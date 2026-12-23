"""Análise multivariável dos 20 ativos (2019-2022).

Calcula:
- Matriz de correlação (Pearson) entre todos os ativos
- Top pares mais correlacionados
- Teste de cointegração (Engle-Granger) para pares correlacionados
- PCA sobre retornos dos 20 ativos
- Half-life de reversão à média para pares cointegrados

Gera relatório Markdown em reports/research/multivariavel/.
"""
from __future__ import annotations

import itertools
import json
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.research.multivariavel import (
    cointegracao_engle_granger,
    matriz_correlacao,
    pca_analise,
    shrinkage_covariancia,
)

ATIVOS = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

OUT_DIR = os.path.join(ROOT, "reports", "research", "multivariavel")


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)

    # Carregar preços e retornos
    precos = {}
    retornos = {}
    for ativo in ATIVOS:
        try:
            candles = carregar_candles(ativo, 2019, 2022)
            p = np.array([c.fechamento for c in candles], dtype=float)
            precos[ativo] = p
            retornos[ativo] = np.diff(np.log(p))
            print(f"{ativo}: {len(p)} candles")
        except Exception as exc:
            print(f"{ativo}: ERRO {exc}")

    # Alinhar comprimentos (usar mínimo)
    min_len = min(len(r) for r in retornos.values())
    for ativo in retornos:
        retornos[ativo] = retornos[ativo][:min_len]

    # Matriz de retornos (n_obs, n_ativos)
    R = np.column_stack([retornos[a] for a in ATIVOS])

    # Matriz de correlação
    corr = matriz_correlacao(R)

    # Top pares correlacionados
    pares = []
    for i in range(len(ATIVOS)):
        for j in range(i + 1, len(ATIVOS)):
            pares.append((ATIVOS[i], ATIVOS[j], float(corr[i, j])))
    pares.sort(key=lambda x: abs(x[2]), reverse=True)

    # Cointegração para top 10 pares
    top_pares = pares[:10]
    coint_results = []
    for a1, a2, rho in top_pares:
        res = cointegracao_engle_granger(precos[a1][:min_len + 1], precos[a2][:min_len + 1])
        coint_results.append({"ativo1": a1, "ativo2": a2, "correlacao": rho, **res})
        print(f"{a1}-{a2}: rho={rho:.3f}, cointegrado={res.get('cointegrado')}, "
              f"half_life={res.get('half_life')}")

    # PCA
    pca = pca_analise(R, n_componentes=5)
    print(f"PCA: variância acumulada (5 comp) = {pca['variancia_acumulada'][-1]:.3f}")

    # Shrinkage
    S = shrinkage_covariancia(R, delta=0.5)

    resultados = {
        "gerado_em": datetime.now().isoformat(),
        "periodo": "2019-2022",
        "n_observacoes": min_len,
        "n_ativos": len(ATIVOS),
        "correlacao": {f"{ATIVOS[i]}-{ATIVOS[j]}": float(corr[i, j])
                       for i in range(len(ATIVOS)) for j in range(i + 1, len(ATIVOS))},
        "top_pares_correlacao": [{"ativo1": a1, "ativo2": a2, "rho": rho} for a1, a2, rho in pares[:15]],
        "cointegracao": coint_results,
        "pca": pca,
        "shrinkage_covariancia": S.tolist(),
    }

    json_path = os.path.join(OUT_DIR, "multivariavel_20_ativos.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    # Markdown
    md_path = os.path.join(OUT_DIR, "relatorio_multivariavel.md")
    linhas = []
    linhas.append("# Relatório de Análise Multivariável — 20 Ativos (2019-2022)")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append("")
    linhas.append("## Top 15 pares mais correlacionados")
    linhas.append("")
    linhas.append("| Par | Correlação (Pearson) |")
    linhas.append("|-----|---------------------|")
    for a1, a2, rho in pares[:15]:
        linhas.append(f"| {a1}-{a2} | {rho:.4f} |")

    linhas.append("")
    linhas.append("## Teste de cointegração (Engle-Granger) — top 10 pares")
    linhas.append("")
    linhas.append("| Par | Correlação | Beta (hedge) | ADF p-valor | Cointegrado? | Half-life |")
    linhas.append("|-----|-----------|-------------|-------------|-------------|-----------|")
    for c in coint_results:
        hl = c.get("half_life", float("inf"))
        hl_str = f"{hl:.1f}" if np.isfinite(hl) else "inf"
        linhas.append(
            f"| {c['ativo1']}-{c['ativo2']} | {c['correlacao']:.4f} | "
            f"{c.get('beta', 0):.4f} | {c.get('adf_p_valor', 0):.4f} | "
            f"{'Sim' if c.get('cointegrado') else 'Não'} | {hl_str} |"
        )

    linhas.append("")
    linhas.append("## PCA — variância explicada")
    linhas.append("")
    linhas.append("| Componente | Variância Explicada | Acumulada |")
    linhas.append("|------------|---------------------|-----------|")
    for i in range(len(pca["variancia_explicada"])):
        linhas.append(
            f"| PC{i + 1} | {pca['variancia_explicada'][i]:.4f} | "
            f"{pca['variancia_acumulada'][i]:.4f} |"
        )

    linhas.append("")
    linhas.append("## Conclusões científicas")
    linhas.append("")
    linhas.append("- Correlações entre ativos do mesmo setor são mais altas (bancos, energia).")
    linhas.append("- Cointegração identifica pares com relação de equilíbrio de longo prazo.")
    linhas.append("- Half-life indica velocidade de reversão à média do spread.")
    linhas.append("- PCA revela fatores latentes (mercado, setor, estilo).")
    linhas.append("- Shrinkage de covariância melhora estabilidade de estimativas.")
    linhas.append("- Dados preservados para pesquisa V6 (Arbitragem estatística, Portfólio).")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório gerado: {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
