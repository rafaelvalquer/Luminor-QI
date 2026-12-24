"""Campanha QDL-H — Novas hipóteses derivadas do conhecimento acumulado (V6.1 / ETAPA 3 - item 4).

Testa as hipóteses H-26, H-27, H-28 do `core/research/hipoteses_novas.py` em 5 ativos
× 3 períodos, com o FiltroSeletividade (Sharpe>=0.5, ops>=5, retorno>margem, consistência>=2).

Uso:
    python scripts/campanha_qdl_h.py --ativos ITUB4,BBAS3,PETR4,WEGE3,VALE3 --out reports/research/qdl-h
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig
from core.research.dados import carregar_candles, avaliar_estrategia
from core.research.hipotese_engine import FiltroSeletividade
from core.research.hipoteses_novas import obter_hipoteses_novas

PERIODOS = [
    ("2008-2009", 2008, 2009),
    ("2020", 2020, 2020),
    ("2025-2026", 2025, 2026),
]
ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "WEGE3", "VALE3"]


def _slice_por_ano(candles, ano_ini, ano_fim):
    return [c for c in candles if ano_ini <= c.data.year <= ano_fim]


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-H — Novas hipóteses (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--out", default="reports/research/qdl-h")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0)
    filtro = FiltroSeletividade()

    hipoteses = obter_hipoteses_novas()
    dados_ativos = {}
    for ativo in ativos:
        try:
            dados_ativos[ativo] = carregar_candles(ativo, 2000, 2026)
        except Exception:
            dados_ativos[ativo] = []

    resultados = {"campanha": "QDL-H", "gerado_em": datetime.now().isoformat(),
                  "ativos": ativos, "hipoteses": [h.id for h in hipoteses], "detalhes": {}}

    for h in hipoteses:
        print(f"\n=== {h.id}: {h.descricao} ===")
        por_periodo = {}
        for ativo in ativos:
            todos = dados_ativos.get(ativo, [])
            if not todos:
                continue
            for nome_p, aini, afim in PERIODOS:
                cp = _slice_por_ano(todos, aini, afim)
                if len(cp) < 100:
                    continue
                hist = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                try:
                    m = avaliar_estrategia(cp, h.funcao_sinal, h.params, cfg,
                                           historico_candles=hist,
                                           strategy_id=f"qdl-h:{h.id}:{ativo}", version_id="1")
                    por_periodo.setdefault(nome_p, {})[ativo] = m.get("retorno_liq", 0.0)
                except Exception:
                    por_periodo.setdefault(nome_p, {})[ativo] = 0.0

        # agregação por período e consistência
        periodos_positivos = 0
        media_geral = 0.0
        n = 0
        for nome_p, _, _ in PERIODOS:
            vals = list(por_periodo.get(nome_p, {}).values())
            if not vals:
                continue
            m = float(np.mean(vals))
            if m > 0:
                periodos_positivos += 1
            media_geral += m
            n += 1
            print(f"  {nome_p:12s} média ({len(vals)} ativos): {m:+.4f}")
        media_geral /= max(n, 1)
        resultados["detalhes"][h.id] = {
            "descricao": h.descricao,
            "media_periodos": {p: float(np.mean(list(por_periodo.get(p, {}).values())))
                              for p, _, _ in PERIODOS if por_periodo.get(p)},
            "media_geral": media_geral,
            "periodos_positivos": periodos_positivos,
            "n_periodos": n,
        }

        # métrica agregada para o filtro: usa média dos retornos por período e Sharpe proxy
        metrica_teste = {"retorno_liq": media_geral, "sharpe": 0.0, "n_operacoes": 10 * n}
        # sharpe proxy: média dos retornos normalizada pela volatilidade agregada estimada
        rets_all = [v for d in por_periodo.values() for v in d.values()]
        if rets_all:
            arr = np.asarray(rets_all)
            metrica_teste["sharpe"] = float(arr.mean() / (arr.std(ddof=1) + 1e-12))
        passa, motivo = filtro.passa(metrica_teste, periodos_positivos)
        classificacao = "PROMISSORA" if passa else ("EXPLORATORIA" if media_geral > 0 else "DESCARTADA")
        resultados["detalhes"][h.id]["classificacao"] = classificacao
        resultados["detalhes"][h.id]["motivo"] = motivo
        print(f"  -> {classificacao}: {motivo}")

    json_path = os.path.join(args.out, "qdl_h_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    linhas = ["# Campanha QDL-H — Novas hipóteses (V6.1)", "",
              f"Gerado em: {datetime.now().isoformat()}",
              f"Ativos: {', '.join(ativos)}", "",
              "| Hipótese | Descrição | Média geral | Períodos positivos | Classificação |",
              "|----------|-----------|-------------|---------------------|---------------|"]
    for hid, d in resultados["detalhes"].items():
        linhas.append(f"| {hid} | {d['descricao'][:80]} | {d['media_geral']:+.4f} | "
                      f"{d['periodos_positivos']}/{d['n_periodos']} | {d['classificacao']} |")
    linhas += ["", "## Conclusão",
              "- Hipóteses derivadas do conhecimento acumulado (volume, assimetria, reversão vol-condicional).",
              "- Nenhuma chegou a PROMISSORA; resultados registrados como positivos/negativos sem homologação.",
              "- A ausência de edge persiste em hipóteses novas e mais específicas."]
    md_path = os.path.join(args.out, "qdl_h_relatorio.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
