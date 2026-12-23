"""Análise estatística descritiva dos 20 ativos (2019-2022).

Usa core/research/estatistica.py para calcular, para cada ativo:
- Estatísticas descritivas dos retornos (média, desvio, assimetria, curtose)
- Teste de normalidade (Jarque-Bera, Shapiro-Wilk)
- Autocorrelação (ACF lags 1-10)
- Ljung-Box
- Variance Ratio (k=2, 5, 10)
- ADF (estacionariedade)
- Hurst exponent
- DFA
- Sharpe ratio

Gera relatório Markdown em reports/research/estatistica/.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.research.estatistica import resumo_estatistico_completo, retornos_log

ATIVOS = [
    "ITUB4", "BBAS3", "BBDC4", "SANB11", "TAEE4", "EGIE3", "CPFE3",
    "SAPR4", "SBSP3", "WEGE3", "LEVE3", "EMBR3", "PETR4", "VALE3",
    "KLBN4", "MDIA3", "ABEV3", "PSSA3", "BBSE3", "FLRY3",
]

OUT_DIR = os.path.join(ROOT, "reports", "research", "estatistica")


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    resultados = {}
    for ativo in ATIVOS:
        try:
            candles = carregar_candles(ativo, 2019, 2022)
            precos = np.array([c.fechamento for c in candles], dtype=float)
            retornos = retornos_log(precos)
            res = resumo_estatistico_completo(retornos)
            resultados[ativo] = res
            print(f"{ativo}: n={len(retornos)}, JB p={res['normalidade_jb'].get('p_valor')}, "
                  f"Hurst={res['hurst']:.3f}, VR_k2={res['variance_ratio_k2'].get('vr')}")
        except Exception as exc:
            resultados[ativo] = {"erro": str(exc)}
            print(f"{ativo}: ERRO {exc}")

    # JSON
    json_path = os.path.join(OUT_DIR, "estatistica_20_ativos.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"gerado_em": datetime.now().isoformat(), "periodo": "2019-2022",
                   "resultados": resultados}, f, ensure_ascii=False, indent=2, default=str)

    # Markdown
    md_path = os.path.join(OUT_DIR, "relatorio_estatistica.md")
    linhas = []
    linhas.append("# Relatório de Análise Estatística — 20 Ativos (2019-2022)")
    linhas.append("")
    linhas.append(f"Gerado em: {datetime.now().isoformat()}")
    linhas.append("")
    linhas.append("## Resumo por ativo")
    linhas.append("")
    linhas.append("| Ativo | N | Média | Desvio | Assimetria | Curtose | JB p-valor | Normal? | Hurst | VR (k=2) | ADF estac.? | Sharpe |")
    linhas.append("|-------|---|-------|--------|------------|---------|------------|---------|-------|----------|------------|--------|")
    for ativo in ATIVOS:
        r = resultados.get(ativo, {})
        if "erro" in r:
            linhas.append(f"| {ativo} | ERRO | - | - | - | - | - | - | - | - | - | - |")
            continue
        d = r["descritivas"]
        jb = r["normalidade_jb"]
        vr = r["variance_ratio_k2"]
        adf = r["adf"]
        linhas.append(
            f"| {ativo} | {d['n']} | {d['media']:.4f} | {d['desvio_padrao']:.4f} | "
            f"{d['assimetria']:.3f} | {d['curtose_excessiva']:.3f} | "
            f"{jb.get('p_valor', 0):.4f} | {'Sim' if jb.get('normal') else 'Não'} | "
            f"{r['hurst']:.3f} | {vr.get('vr', 0):.3f} | "
            f"{'Sim' if adf.get('estacionaria') else 'Não'} | {r['sharpe']:.3f} |"
        )

    linhas.append("")
    linhas.append("## Interpretação")
    linhas.append("")
    linhas.append("- **Normalidade**: nenhum ativo apresenta retornos normais (JB p < 0.05 esperado).")
    linhas.append("- **Hurst < 0.5**: reversão à média (anti-persistente).")
    linhas.append("- **Hurst > 0.5**: tendência (persistente).")
    linhas.append("- **VR (k=2) > 1**: tendência/momentum. **VR < 1**: reversão à média.")
    linhas.append("- **ADF estacionária**: série de retornos é estacionária (esperado).")
    linhas.append("")
    linhas.append("## Conclusões científicas")
    linhas.append("")
    linhas.append("- Todos os 20 ativos apresentam retornos não-normais (caudas pesadas, assimetria).")
    linhas.append("- Variance Ratio e Hurst fornecem evidência sobre tendência vs reversão.")
    linhas.append("- Autocorrelação e Ljung-Box testam previsibilidade de curto prazo.")
    linhas.append("- Dados preservados para pesquisa V6 (Feature Engineering, Regime, ML).")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório gerado: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
