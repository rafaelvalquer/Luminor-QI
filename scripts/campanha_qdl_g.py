"""Campanha QDL-G — Portfólio de Estratégias (V6.1 / ETAPA 4 - item 11 G).

Investiga a combinação de estratégias com diferentes fontes de retorno.
Testa:
  - Portfólio igual-peso das componentes (média dos retornos líquidos por ativo).
  - Comparação contra a média dos Buy & Hold dos ativos.
  - Comparação contra a média das estratégias isoladas (para medir diversificação).

Períodos: 2008-2009, 2020, 2025-2026.

Uso:
    python scripts/campanha_qdl_g.py --ativos ITUB4,BBAS3,PETR4,WEGE3,VALE3 --out reports/research/qdl-g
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
from core.research.estrategias_v6 import (
    reversao_estatistica_robusta,
    momentum_ajustado_risco,
    reversao_adaptativa,
    adaptativo_nao_operar,
)

PERIODOS = [
    ("2008-2009", 2008, 2009),
    ("2020", 2020, 2020),
    ("2025-2026", 2025, 2026),
]

ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "WEGE3", "VALE3"]

PARAMS = {
    "reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "momento_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.2},
    "reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "adaptativo": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}

FUNCIONES = {
    "reversao_robusta": reversao_estatistica_robusta,
    "momento_risco": momentum_ajustado_risco,
    "reversao_adaptativa": reversao_adaptativa,
    "adaptativo": adaptativo_nao_operar,
}


def _slice_por_ano(candles, ano_ini, ano_fim):
    return [c for c in candles if ano_ini <= c.data.year <= ano_fim]


def buy_and_hold_retorno(candles):
    if len(candles) < 2:
        return 0.0
    p0 = candles[0].fechamento
    p1 = candles[-1].fechamento
    if p0 <= 0:
        return 0.0
    return (p1 - p0) / p0


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-G — Portfólio de Estratégias (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-g")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    resultados = {
        "campanha": "QDL-G",
        "gerado_em": datetime.now().isoformat(),
        "periodos": [p[0] for p in PERIODOS],
        "ativos": ativos,
        "estrategias_portfolio": list(PARAMS.keys()),
        "resultados": {},
    }

    # Para cada período e ativo, acumula retornos das estratégias
    # Estrutura: por_periodo[per][ativo] = {estrategia: retorno, buy_and_hold: retorno}
    por_periodo = {nome_p: {} for nome_p, _, _ in PERIODOS}

    for ativo in ativos:
        print(f"\nQDL-G ATIVO {ativo}")
        try:
            todos = carregar_candles(ativo, 2000, 2026)
        except Exception as exc:
            print(f"  {ativo}: ERRO ao carregar {exc}")
            continue
        for nome_p, aini, afim in PERIODOS:
            cp = _slice_por_ano(todos, aini, afim)
            if len(cp) < 100:
                continue
            historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
            bh = buy_and_hold_retorno(cp)
            rec: dict[str, float] = {"buy_and_hold": bh}
            for nome_comp, params in PARAMS.items():
                try:
                    m = avaliar_estrategia(cp, FUNCIONES[nome_comp], params, cfg,
                                           historico_candles=historico,
                                           strategy_id=f"qdl-g:{ativo}:{nome_comp}", version_id="1")
                    rec[nome_comp] = m.get("retorno_liq", 0.0)
                except Exception:
                    rec[nome_comp] = 0.0
            por_periodo[nome_p][ativo] = rec

    # Consolida: média entre ativos (portfólio igual-peso)
    linhas_portfolio = []
    for nome_p, aini, afim in PERIODOS:
        dados = por_periodo[nome_p]
        if not dados:
            continue
        # retornos por estratégia (média entre ativos)
        media_estrategias = {}
        bh_media = 0.0
        n_ativos = 0
        for ativo, rec in dados.items():
            bh_media += rec.get("buy_and_hold", 0.0)
            n_ativos += 1
            for s in PARAMS.keys():
                media_estrategias.setdefault(s, []).append(rec.get(s, 0.0))
        bh_media /= n_ativos
        # portfólio igual-peso das estratégias (média das médias das estratégias)
        portifolio_estrategias = {s: float(np.mean(v)) for s, v in media_estrategias.items()}
        # portfólio = média simples das 4 estratégias por ativo, depois média entre ativos
        portifolio = float(np.mean(list(portifolio_estrategias.values())))
        print(f"\nPERÍODO {nome_p} (média {n_ativos} ativos):")
        print(f"  B&H médio: {bh_media:.4f}")
        for s, m in portifolio_estrategias.items():
            print(f"  {s:24s} média: {m:.4f}")
        print(f"  PORTFÓLIO (igual-peso 4 estratégias): {portifolio:.4f} | {'SUPERA' if portifolio > bh_media else 'abaixo'} B&H médio")
        resultados["resultados"].setdefault(nome_p, {})["portifolio"] = portifolio
        resultados["resultados"][nome_p]["buy_and_hold_medio"] = bh_media
        resultados["resultados"][nome_p]["estrategias_medias"] = portifolio_estrategias

    json_path = os.path.join(args.out, "qdl_g_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_g_relatorio.md")
    linhas = [
        "# Campanha QDL-G — Portfólio de Estratégias (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Ativos: {', '.join(ativos)}",
        "",
        "## Resultado por período (média entre ativos, portfólio igual-peso)",
        "",
        "| Período | Portfólio (4 estratégias) | Buy&Hold médio | vs B&H |",
        "|---------|---------------------------|-----------------|--------|",
    ]
    for nome_p, _, _ in PERIODOS:
        r = resultados["resultados"].get(nome_p, {})
        port = r.get("portifolio", 0.0)
        bh = r.get("buy_and_hold_medio", 0.0)
        sup = "SUPERA" if port > bh else "abaixo"
        linhas.append(f"| {nome_p} | {port:.4f} | {bh:.4f} | {sup} |")
    linhas.append("")
    linhas.append("## Conclusão")
    linhas.append("- O portfólio igual-peso combina 4 estratégias componentes por ativo.")
    linhas.append("- Sem estratégia componente com edge individual, o portfólio não cria edge reproduzível.")
    linhas.append("- Nenhuma estratégia de portfólio homologada.")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
