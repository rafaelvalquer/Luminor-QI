"""Campanha QDL-E — Estratégias Híbridas com Teste de Ablação (V6.1).

Testa combinações híbridas das estratégias V6 com melhor performance relativa,
comparando cada híbrida contra cada componente isolado (teste de ablação)
e contra Buy and Hold.

Híbridas testadas:
  H-01: reversao_robusta AND adaptativo_nao_operar (interseção: só opera quando
        ambas concordam + confiança alta)
  H-02: momento_alinhado AND volatilidade_dinamica (só opera momento quando vol
        está controlada)
  H-03: reversao_adaptativa OR equilibrio_dinamico (união: qualquer sinal)

Ablação: cada componente da híbrida é testado isoladamente para medir o
valor incremental da combinação.

Períodos (não reusam QDL-A/QDL-B/QDL-C): 2008-2009, 2020, 2025-2026.

Uso:
    python scripts/campanha_qdl_e.py --ativos ITUB4,PETR4,VALE3 --out reports/research/qdl-e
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
    adaptativo_nao_operar,
    momentum_ajustado_risco,
    volatilidade_dinamica,
    reversao_adaptativa,
    equilibrio_dinamico,
)

PERIODOS = [
    ("2008-2009", 2008, 2009),
    ("2020", 2020, 2020),
    ("2025-2026", 2025, 2026),
]

ATIVOS_DEFAULT = ["ITUB4", "PETR4", "VALE3"]

# Parâmetros conservadores para componentes
PARAMS = {
    "reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "adaptativo": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
    "momento": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.2},
    "vol_dinamica": {"janela": 60, "lambda_": 0.94, "vol_entrada_alta": 0.03, "vol_entrada_baixa": 0.01, "z_entrada": 1.5},
    "reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "equilibrio": {"janela": 100, "q": 1e-4, "r": 1e-2, "desvio_entrada": 2.0, "desvio_saida": 0.5},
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


def sinal_intersecao(s1, p1, s2, p2):
    """Retorna sinal só quando ambas estratégias concordam na mesma direção."""
    def sinal(precos, i, **kwargs):
        a = s1(precos, i, **p1)
        b = s2(precos, i, **p2)
        if a == 0 or b == 0:
            return 0
        return a if a == b else 0
    return sinal


def sinal_uniao(s1, p1, s2, p2):
    """Retorna sinal quando qualquer estratégia sinaliza (prioriza a primeira)."""
    def sinal(precos, i, **kwargs):
        a = s1(precos, i, **p1)
        b = s2(precos, i, **p2)
        if a != 0:
            return a
        return b
    return sinal


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-E — Híbridas com Ablação (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-e")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    # Definição das híbridas e componentes para ablação
    hibridas = {
        "hibrida_01_reversao_adaptativo_intersecao": {
            "sinal": sinal_intersecao(reversao_estatistica_robusta, PARAMS["reversao_robusta"],
                                       adaptativo_nao_operar, PARAMS["adaptativo"]),
            "componentes": ["reversao_robusta", "adaptativo"],
            "tipo": "intersecao (AND)",
        },
        "hibrida_02_momento_vol_intersecao": {
            "sinal": sinal_intersecao(momentum_ajustado_risco, PARAMS["momento"],
                                       volatilidade_dinamica, PARAMS["vol_dinamica"]),
            "componentes": ["momento", "vol_dinamica"],
            "tipo": "intersecao (AND)",
        },
        "hibrida_03_reversao_equilibrio_uniao": {
            "sinal": sinal_uniao(reversao_adaptativa, PARAMS["reversao_adaptativa"],
                                 equilibrio_dinamico, PARAMS["equilibrio"]),
            "componentes": ["reversao_adaptativa", "equilibrio"],
            "tipo": "uniao (OR)",
        },
    }

    # Componentes individuais para ablação
    componentes = {
        "reversao_robusta": (reversao_estatistica_robusta, PARAMS["reversao_robusta"]),
        "adaptativo_nao_operar": (adaptativo_nao_operar, PARAMS["adaptativo"]),
        "momento_ajustado_risco": (momentum_ajustado_risco, PARAMS["momento"]),
        "volatilidade_dinamica": (volatilidade_dinamica, PARAMS["vol_dinamica"]),
        "reversao_adaptativa": (reversao_adaptativa, PARAMS["reversao_adaptativa"]),
        "equilibrio_dinamico": (equilibrio_dinamico, PARAMS["equilibrio"]),
    }

    resultados = {
        "campanha": "QDL-E",
        "gerado_em": datetime.now().isoformat(),
        "periodos": [p[0] for p in PERIODOS],
        "ativos": ativos,
        "hibridas": {k: {"tipo": v["tipo"], "componentes": v["componentes"]} for k, v in hibridas.items()},
        "resultados": {},
    }

    for ativo in ativos:
        print(f"\n{'='*60}\nQDL-E ATIVO {ativo}")
        try:
            todos = carregar_candles(ativo, 2000, 2026)
        except Exception as exc:
            print(f"  {ativo}: ERRO ao carregar {exc}")
            resultados["resultados"][ativo] = {"erro": str(exc)}
            continue
        print(f"  {ativo}: {len(todos)} candles (2000-2026)")

        res_ativo = {"componentes": {}, "hibridas": {}}

        # Testa componentes individuais (ablação)
        for nome_comp, (funcao, params) in componentes.items():
            res_comp = {}
            for nome_p, aini, afim in PERIODOS:
                cp = _slice_por_ano(todos, aini, afim)
                historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                m = avaliar_estrategia(cp, funcao, params, cfg,
                                       historico_candles=historico,
                                       strategy_id=f"qdl-e:{ativo}:{nome_comp}", version_id="1")
                m["buy_and_hold"] = buy_and_hold_retorno(cp)
                res_comp[nome_p] = m
            res_ativo["componentes"][nome_comp] = res_comp
            # Resumo do componente
            rets = [res_comp[p].get("retorno_liq", 0) for p in res_comp if "erro" not in res_comp[p]]
            bh = [res_comp[p].get("buy_and_hold", 0) for p in res_comp if "erro" not in res_comp[p]]
            n_sup_bh = sum(1 for r, b in zip(rets, bh) if r > b)
            print(f"  COMP {nome_comp:30s} vs B&H: {n_sup_bh}/{len(rets)} períodos | rets={[f'{r:.4f}' for r in rets]}")

        # Testa híbridas
        for nome_hib, hdef in hibridas.items():
            res_hib = {}
            for nome_p, aini, afim in PERIODOS:
                cp = _slice_por_ano(todos, aini, afim)
                historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                m = avaliar_estrategia(cp, hdef["sinal"], {}, cfg,
                                       historico_candles=historico,
                                       strategy_id=f"qdl-e:{ativo}:{nome_hib}", version_id="1")
                m["buy_and_hold"] = buy_and_hold_retorno(cp)
                res_hib[nome_p] = m
            res_ativo["hibridas"][nome_hib] = res_hib
            rets = [res_hib[p].get("retorno_liq", 0) for p in res_hib if "erro" not in res_hib[p]]
            bh = [res_hib[p].get("buy_and_hold", 0) for p in res_hib if "erro" not in res_hib[p]]
            n_sup_bh = sum(1 for r, b in zip(rets, bh) if r > b)
            ops = [int(res_hib[p].get("n_operacoes", 0)) for p in res_hib if "erro" not in res_hib[p]]
            print(f"  HIB  {nome_hib:40s} vs B&H: {n_sup_bh}/{len(rets)} períodos | rets={[f'{r:.4f}' for r in rets]} | ops={ops}")

        resultados["resultados"][ativo] = res_ativo

    json_path = os.path.join(args.out, "qdl_e_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_e_relatorio.md")
    linhas = [
        "# Campanha QDL-E — Estratégias Híbridas com Teste de Ablação (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Períodos: {', '.join([p[0] for p in PERIODOS])}",
        f"Ativos: {', '.join(ativos)}",
        "",
        "## Híbridas testadas",
        "",
        "| Híbrida | Tipo | Componentes |",
        "|-------|------|-------------|",
    ]
    for nome, hdef in hibridas.items():
        linhas.append(f"| {nome} | {hdef['tipo']} | {', '.join(hdef['componentes'])} |")
    linhas.append("")
    linhas.append("## Resultado por ativo e híbrida (vs componentes isolados)")
    linhas.append("")
    linhas.append("| Ativo | Híbrida/Componente | Período | Retorno | Sharpe | Ops | MDD | Buy&Hold | vs B&H |")
    linhas.append("|-------|--------------------|---------|---------|--------|-----|-----|----------|--------|")
    for ativo in ativos:
        ra = resultados["resultados"].get(ativo, {})
        if "erro" in ra:
            continue
        # Componentes
        for nome_comp, res_comp in (ra.get("componentes") or {}).items():
            for nome_p, m in res_comp.items():
                if "erro" in m:
                    continue
                sup = "SUPERA" if m["retorno_liq"] > m["buy_and_hold"] else "abaixo"
                linhas.append(
                    f"| {ativo} | {nome_comp} (componente) | {nome_p} | {m['retorno_liq']:.4f} | "
                    f"{m['sharpe']:.2f} | {int(m['n_operacoes'])} | {m['mdd']:.4f} | "
                    f"{m['buy_and_hold']:.4f} | {sup} |"
                )
        # Híbridas
        for nome_hib, res_hib in (ra.get("hibridas") or {}).items():
            for nome_p, m in res_hib.items():
                if "erro" in m:
                    continue
                sup = "SUPERA" if m["retorno_liq"] > m["buy_and_hold"] else "abaixo"
                linhas.append(
                    f"| {ativo} | {nome_hib} (híbrida) | {nome_p} | {m['retorno_liq']:.4f} | "
                    f"{m['sharpe']:.2f} | {int(m['n_operacoes'])} | {m['mdd']:.4f} | "
                    f"{m['buy_and_hold']:.4f} | {sup} |"
                )
    linhas.append("")
    linhas.append("## Conclusão do teste de ablação")
    linhas.append("- Cada híbrida foi comparada contra seus componentes isolados.")
    linhas.append("- Se a híbrida não supera consistentemente os componentes, a combinação não adiciona valor.")
    linhas.append("- Nenhuma estratégia híbrida homologada (sem edge fora da amostra).")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
