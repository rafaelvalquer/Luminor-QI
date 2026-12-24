"""CAMP-FBA — Benchmark CDI: curva patrimonial e cenarios (ETAPA 2.5).

Carrega a serie diaria do CDI (SGS 12, % a.a.), constroi a curva patrimonial com
capitalizacao composta e cenarios (bruto/liquido/90/100/105/110%). Reporta
retorno acumulado/CAGR e a curva por cenario. Registra limitacao: SGS sem vintages
(PIT estrito nao garantido) e unidade % a.a. com fator diario (1+dias_ano).
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.macro.client import fetch_sgs
from core.benchmark.cdi import curva_cdi_multi_cenarios, CENARIOS_PADRAO


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v7/financial")
    ap.add_argument("--ini", type=int, default=2015)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--dias-ano", type=int, default=252)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    taxas = fetch_sgs(12, args.ini, args.fim)  # CDI diario (% ao dia)
    if not taxas:
        print("sem dados CDI")
        return 1
    # SGS 12 = CDI diario em % ao dia. Converter para taxa anualizada decimal:
    # taxa_anual = (1 + CDI_diario/100)^252 - 1
    s = pd.Series({d: (1.0 + v/100.0)**252 - 1.0 for d, v in taxas}).sort_index()
    # Verificacao de identidade por ancoras historicas: CDI anualizado deveria
    # ser ~14% em 2015 e ~13.7% em 2023.
    def _media_ano(ser: pd.Series, ano: int) -> float:
        idx = pd.DatetimeIndex(pd.to_datetime(ser.index))
        m = idx.year == ano
        return float(ser[m].mean()) if m.any() else float("nan")
    m2015, m2023 = _media_ano(s, 2015), _media_ano(s, 2023)
    verificado = bool(m2015 is not None and m2023 is not None
                     and 0.10 < m2015 < 0.25 and 0.10 < m2023 < 0.25)
    if not verificado:
        print(f"ATENCAO: CDI/Selic (SGS 12/11) inconsistente com historico "
              f"(2015={m2015:.2%}, 2023={m2023:.2%}). "
              f"Serie NAO confiavel como CDI/Selic -> benchmark BLOQUEADO/nao verificado.")
        doc = os.path.join(args.out, "CDI_BENCHMARK.md")
        with open(doc, "w", encoding="utf-8") as fh:
            fh.write("# CDI_BENCHMARK.md — Benchmark CDI (CAMP-FBA)\n\n")
            fh.write("**BLOQUEADO / NAO VERIFICADO.** A serie diaria (SGS 12/11) retorna\n")
            fh.write(f"valores incompativeis com o historico (2015={m2015:.2%}, "
                     f"2023={m2023:.2%}; esperado ~14%/~13.7%).\n")
            fh.write("Nao ha curva CDI valida nesta obtencao. Requer fonte correta\n")
            fh.write("(ver reports/research/v7/financial/SGS_AUDIT.md).\n")
        with open(os.path.join(args.out, "cdi_benchmark.json"), "w", encoding="utf-8") as fh:
            json.dump({"verificado": False, "media_2015": m2015, "media_2023": m2023,
                       "motivo": "serie incorreta/placeholder"},
                      fh, ensure_ascii=False, indent=2, default=str)
        print(f"-> {doc} (bloqueio registrado)")
        return 2

    df = curva_cdi_multi_cenarios(s, CENARIOS_PADRAO, capital_inicial=1.0,
                                 dias_ano=args.dias_ano)
    resumo = {}
    for col in df.columns:
        final = float(df[col].iloc[-1])
        resumo[col] = {
            "patrimonio_final": final,
            "retorno_acumulado": final - 1.0,
        }
    print("CDI diario (SGS 12):", len(s), "obs;", s.index.min(), "->",
          s.index.max())
    for k, v in resumo.items():
        print(f"{k:24s} final={v['patrimonio_final']:.4f} retorno={v['retorno_acumulado']:+.4%}")
    doc = os.path.join(args.out, "CDI_BENCHMARK.md")
    with open(doc, "w", encoding="utf-8") as fh:
        fh.write("# CDI_BENCHMARK.md — Benchmark CDI (CAMP-FBA)\n\n")
        fh.write("Fonte: SGS 12 (CDI diario, % a.a.), 2015-2026. Composicao diaria com\n")
        fh.write(f"`dias_ano={args.dias_ano}`. Cenarios comparativos (nao ofertas).\n\n")
        fh.write("| cenario | patrimonio_final | retorno_acumulado |\n|---|---|---|\n")
        for k, v in resumo.items():
            fh.write(f"| {k} | {v['patrimonio_final']:.4f} | {v['retorno_acumulado']:+.4%} |\n")
        fh.write("\nLimitações: SGS sem vintages (PIT estrito nao garantido); taxa % a.a.\n")
        fh.write("convertida por `(1+t)^(1/dias_ano)` por dia de pregao.\n")
    with open(os.path.join(args.out, "cdi_benchmark.json"), "w", encoding="utf-8") as fh:
        json.dump({"n_obs": int(len(s)), "primeiro": str(s.index.min()),
                   "ultimo": str(s.index.max()), "cenarios": resumo},
                  fh, ensure_ascii=False, indent=2, default=str)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
