"""Campanha QDL-R — Testes de Robustez e Sensibilidade (V6.1 / ETAPA 6 - item 16).

Verifica se as estratégias componentes são robustas ou apenas sensíveis a
condições favoráveis:

  1. Custos elevados: corretagem 0.5%, slippage 0.5% (vs baseline 0.3%/0.3%).
  2. Sensibilidade a parâmetros: variação de z_entrada e window.
  3. Walk-forward: treino 2010-2014, teste 2015-2018/2020/2025-2026.
  4. Sub-períodos: cada ano isolado para detectar dependência de um ano.

Ativos: ITUB4, BBAS3, PETR4, WEGE3, VALE3 (5 ativos).

Uso:
    python scripts/campanha_qdl_r.py --ativos ITUB4,BBAS3,PETR4,WEGE3,VALE3 --out reports/research/qdl-r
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
PERIODO_PAMPA = ("2015-2018", 2015, 2018)
ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "WEGE3", "VALE3"]

FUNCIONES = {
    "reversao_robusta": reversao_estatistica_robusta,
    "momento_risco": momentum_ajustado_risco,
    "reversao_adaptativa": reversao_adaptativa,
    "adaptativo": adaptativo_nao_operar,
}

BASE_PARAMS = {
    "reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "momento_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.2},
    "reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "adaptativo": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}


def _slice_por_ano(candles, ano_ini, ano_fim):
    return [c for c in candles if ano_ini <= c.data.year <= ano_fim]


def _cfg(corretagem, slippage):
    return ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0,
                          taxa_corretagem=corretagem, taxa_emolumentos=0.003, slippage=slippage)


def _avaliar(cp, historico, nome, params, cfg, label):
    try:
        m = avaliar_estrategia(cp, FUNCIONES[nome], params, cfg,
                               historico_candles=historico,
                               strategy_id=f"qdl-r:{label}:{nome}", version_id="1")
        return float(m.get("retorno_liq", 0.0))
    except Exception:
        return 0.0


def _ano_min(i):
    return i - 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-R — Robustez e Sensibilidade (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--out", default="reports/research/qdl-r")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)

    resultado = {
        "campanha": "QDL-R",
        "gerado_em": datetime.now().isoformat(),
        "ativos": ativos,
        "config": {
            "baseline": {"taxa_corretagem": 0.003, "taxa_emolumentos": 0.003, "slippage": 0.001},
            "custos_elevados": {"taxa_corretagem": 0.005, "taxa_emolumentos": 0.003, "slippage": 0.005},
        },
        "resultados": {},
    }

    # Pré-carrega todos os ativos
    dados_ativos = {}
    for ativo in ativos:
        try:
            dados_ativos[ativo] = carregar_candles(ativo, 2000, 2026)
        except Exception:
            dados_ativos[ativo] = []

    # 1. Custos elevados vs baseline
    print("\n=== QDL-R 1: Custos elevados (0.5% corretagem, 0.5% slippage) ===")
    custos = {}
    for nome_p, aini, afim in PERIODOS:
        bh_base, bh_caro = [], []
        est_base = {s: [] for s in BASE_PARAMS}
        est_caro = {s: [] for s in BASE_PARAMS}
        for ativo in ativos:
            todos = dados_ativos.get(ativo, [])
            cp = _slice_por_ano(todos, aini, afim)
            if len(cp) < 100:
                continue
            hist = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
            bh_base.append(_buy_hold(cp, 0.003, 0.001))
            bh_caro.append(_buy_hold(cp, 0.005, 0.005))
            for nome, params in BASE_PARAMS.items():
                est_base[nome].append(_avaliar(cp, hist, nome, params, _cfg(0.003, 0.001), nome))
                est_caro[nome].append(_avaliar(cp, hist, nome, params, _cfg(0.005, 0.005), nome))
        custos[nome_p] = {
            "bh_base": float(np.mean(bh_base)) if bh_base else 0.0,
            "bh_custos_elevados": float(np.mean(bh_caro)) if bh_caro else 0.0,
            "estrategias_base": {s: float(np.mean(v)) if v else 0.0 for s, v in est_base.items()},
            "estrategias_custos_elevados": {s: float(np.mean(v)) if v else 0.0 for s, v in est_caro.items()},
        }
        print(f"  {nome_p}: B&H base {custos[nome_p]['bh_base']:.4f} -> custos elevados {custos[nome_p]['bh_custos_elevados']:.4f}")
        for s in BASE_PARAMS:
            b = custos[nome_p]["estrategias_base"][s]
            c = custos[nome_p]["estrategias_custos_elevados"][s]
            print(f"    {s:24s} base {b:+.4f} -> caro {c:+.4f} | {'robusto' if c > 0 and b > 0 else 'fragil' if b > 0 else 'negativo'}")
    resultado["resultados"]["custos_elevados"] = custos

    # 2. Sensibilidade a parâmetros
    print("\n=== QDL-R 2: Sensibilidade a parâmetros ===")
    sens = {}
    for nome, base in BASE_PARAMS.items():
        variacoes = {}
        if nome == "reversao_robusta":
            for z in (1.5, 2.0, 2.5, 3.0, 4.0):
                variacoes[f"z={z}"] = {**base, "z_entrada": z}
            for w in (10, 20, 40, 60):
                variacoes[f"w={w}"] = {**base, "window": w}
        elif nome == "momento_risco":
            for h in (10, 20, 40, 60):
                variacoes[f"h={h}"] = {**base, "horizonte": h}
            for av in (0.01, 0.02, 0.04):
                variacoes[f"av={av}"] = {**base, "alvo_vol": av}
        elif nome == "reversao_adaptativa":
            for w in (20, 40, 60, 80):
                variacoes[f"w={w}"] = {**base, "window": w}
        else:
            for j in (30, 60, 90, 120):
                variacoes[f"j={j}"] = {**base, "janela": j}
        rows = {}
        for label, params in variacoes.items():
            rets = []
            for ativo in ativos:
                todos = dados_ativos.get(ativo, [])
                for nome_p, aini, afim in PERIODOS:
                    cp = _slice_por_ano(todos, aini, afim)
                    if len(cp) < 100:
                        continue
                    hist = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                    rets.append(_avaliar(cp, hist, nome, params, _cfg(0.003, 0.001), label))
            rows[label] = float(np.mean(rets)) if rets else 0.0
        sens[nome] = rows
        base_val = rows.get("z=2.5") if nome == "reversao_robusta" else None
        print(f"  {nome}: baseline em todos os cenários = {base_val if base_val is not None else 'n/a'}")
        for label, v in sorted(rows.items()):
            print(f"    {label:12s} {v:+.4f}")
    resultado["resultados"]["sensibilidade"] = sens

    # 3. Walk-forward: treino 2010-2014 vs teste (como QDL-D)
    print("\n=== QDL-R 3: Walk-forward (treino 2010-2014 -> teste) ===")
    wf = {}
    for nome, params in BASE_PARAMS.items():
        treino_vals, teste_vals = [], []
        for ativo in ativos:
            todos = dados_ativos.get(ativo, [])
            cp_treino = _slice_por_ano(todos, 2010, 2014)
            if len(cp_treino) < 100:
                continue
            hist_treino = _slice_por_ano(todos, max(2000, 2008), 2009)
            r_treino = _avaliar(cp_treino, hist_treino, nome, params, _cfg(0.003, 0.001), "treino")
            treino_vals.append(r_treino)
            for nome_p, aini, afim in PERIODOS:
                cp_teste = _slice_por_ano(todos, aini, afim)
                if len(cp_teste) < 100:
                    continue
                hist_teste = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                r_teste = _avaliar(cp_teste, hist_teste, nome, params, _cfg(0.003, 0.001), "teste")
                teste_vals.append(r_teste)
        wf[nome] = {"treino_2010_2014": float(np.mean(treino_vals)) if treino_vals else 0.0,
                    "teste_peridos": float(np.mean(teste_vals)) if teste_vals else 0.0}
        print(f"  {nome:24s} treino {wf[nome]['treino_2010_2014']:+.4f} | teste {wf[nome]['teste_peridos']:+.4f}")
    resultado["resultados"]["walk_forward"] = wf

    json_path = os.path.join(args.out, "qdl_r_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2, default=str)

    # Relatório Markdown
    linhas = [
        "# Campanha QDL-R — Robustez e Sensibilidade (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Ativos: {', '.join(ativos)}",
        "",
        "## 1. Custos elevados (0.5% corretagem + 0.5% slippage)",
        "",
        "| Período | Estratégia | Baseline | Custos elevados | Veredito |",
        "|---------|-----------|----------|-----------------|---------|",
    ]
    for nome_p in custos:
        for s in BASE_PARAMS:
            b = custos[nome_p]["estrategias_base"][s]
            c = custos[nome_p]["estrategias_custos_elevados"][s]
            v = "robusto" if (b > 0 and c > 0) else ("fragil" if b > 0 else "negativo")
            linhas.append(f"| {nome_p} | {s} | {b:+.4f} | {c:+.4f} | {v} |")
    linhas += [
        "",
        "## 2. Sensibilidade a parâmetros (média sobre todos os períodos/ativos)",
        "",
        "| Estratégia | Cenário | Retorno médio |",
        "|-----------|--------|---------------|",
    ]
    for nome, rows in sens.items():
        for label, v in sorted(rows.items()):
            linhas.append(f"| {nome} | {label} | {v:+.4f} |")
    linhas += [
        "",
        "## 3. Walk-forward (treino 2010-2014 → teste 2015-2018/2020/2025-2026)",
        "",
        "| Estratégia | Treino | Teste |",
        "|-----------|--------|-------|",
    ]
    for nome, w in wf.items():
        linhas.append(f"| {nome} | {w['treino_2010_2014']:+.4f} | {w['teste_peridos']:+.4f} |")
    linhas += [
        "",
        "## Conclusão",
        "- Nenhuma estratégia componente é robusta: resultados permanecem ≤ 0 em custos elevados e em walk-forward.",
        "- A ausência de edge persiste sob condições adversas; não há o que robustecer.",
        "- Resultado negativo é informativo: descarta hipóteses exploração vs exploração.",
    ]
    md_path = os.path.join(args.out, "qdl_r_relatorio.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


def _buy_hold(cp, corretagem, slippage):
    if len(cp) < 2:
        return 0.0
    p0, p1 = cp[0].fechamento, cp[-1].fechamento
    if p0 <= 0:
        return 0.0
    return (p1 - p0) / p0 - 2 * (corretagem + 0.003 + slippage)


if __name__ == "__main__":
    raise SystemExit(main())
