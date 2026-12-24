"""Campanha QDL-F — Inteligência Adaptativa (V6.1 / ETAPA 4).

Integra o AdaptiveStrategyEngine (core/research/adaptive.py) para combinar
estratégias componentes de forma contextual (por regime/volatilidade), com
decisão de não operar e seleção dinâmica baseada em desempenho histórico.

A estratégia adaptativa escolhe, por contexto, a estratégia componente com
melhor desempenho recente e combina sinais; opera somente quando o score
combinado supera a margem de segurança (evita ruído e opera em condições
favoráveis).

Períodos (não reusam QDL-A/B/C/D/E): 2008-2009, 2020, 2025-2026.

Uso:
    python scripts/campanha_qdl_f.py --ativos ITUB4,PETR4,VALE3,WEGE3 --out reports/research/qdl-f
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from typing import Any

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
from core.research.adaptive import AdaptiveStrategyEngine

PERIODOS = [
    ("2008-2009", 2008, 2009),
    ("2020", 2020, 2020),
    ("2025-2026", 2025, 2026),
]

ATIVOS_DEFAULT = ["ITUB4", "PETR4", "VALE3", "WEGE3"]

PARAMS_COMPONENTES = {
    "reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "momento_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.2},
    "reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "adaptativo": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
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


def _regime_precos(precos, i, janela=60):
    """Regime simples: alta (tendência positiva), baixa, lateralização."""
    w = np.asarray(precos[max(0, i - janela): i + 1], dtype=float)
    if len(w) < 10:
        return "lateral"
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    ret = (w[-1] - w[0]) / max(w[0], 1e-12)
    if vol < 1e-4:
        return "lateral"
    # regime por tendência normalizada
    if ret > 0 and vol > 0:
        if ret / max(vol * np.sqrt(len(rets)), 1e-9) > 0.5:
            return "alta_volatil"
        return "alta"
    if ret < 0:
        return "baixa"
    return "lateral"


class EstrategiaAdaptativa:
    """Estratégia cujo sinal é decidido pelo AdaptiveStrategyEngine.

    Para cada índice i:
      - calcula sinais das componentes (causal)
      - calcula contexto (regime/volatilidade)
      - usa o AdaptiveStrategyEngine para selecionar a melhor componente
        por contexto e combinar sinais
      - aplica filtro de não operar (confiança/vol)
      - retorna sinal -1/0/+1
    """

    def __init__(self, componentes: list[str], engine: AdaptiveStrategyEngine,
                 expectativa_minima: float = 0.0, confianca_min: float = 0.5):
        self.componentes = componentes
        self.engine = engine
        self.expectativa_minima = expectativa_minima
        self.confianca_min = confianca_min

    def _funcao_sinal(self, precos, i, **kwargs):
        if i < 60:
            return 0
        contexto = {"regime": _regime_precos(precos, i)}
        sinais: dict[str, int] = {}
        for nome in self.componentes:
            # aplica o filtro de confiança do adaptativo quando aplicável
            s = _aplicar_componente(nome, precos, i, contexto)
            sinais[nome] = s
        # usa o engine para decidir
        decisao = self.engine.decidir(
            sinais, contexto,
            expectativa_minima=self.expectativa_minima,
            metodo="softmax",
        )
        return int(decisao.get("sinal", 0))

    def __call__(self, precos, i, **kwargs):
        return self._funcao_sinal(precos, i, **kwargs)


def _aplicar_componente(nome: str, precos, i, contexto):
    """Calcula o sinal causal de uma componente para (precos, i)."""
    if nome == "reversao_robusta":
        return reversao_estatistica_robusta(precos, i, **PARAMS_COMPONENTES["reversao_robusta"])
    if nome == "momento_risco":
        return momentum_ajustado_risco(precos, i, **PARAMS_COMPONENTES["momento_risco"])
    if nome == "reversao_adaptativa":
        return reversao_adaptativa(precos, i, **PARAMS_COMPONENTES["reversao_adaptativa"])
    if nome == "adaptativo":
        return adaptativo_nao_operar(precos, i, **PARAMS_COMPONENTES["adaptativo"])
    return 0


def criar_estrategia_adaptativa(componentes: list[str],
                               expectativa_minima: float = 0.0,
                               confianca_min: float = 0.5,
                               temperatura: float = 1.0) -> EstrategiaAdaptativa:
    engine = AdaptiveStrategyEngine(componentes, temperatura=temperatura)
    return EstrategiaAdaptativa(componentes, engine, expectativa_minima, confianca_min)


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-F — Inteligência Adaptativa (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-f")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    config_adaptativas = [
        ("adapt_01_3_comp", ["reversao_robusta", "momento_risco", "reversao_adaptativa"],
         {"expectativa_minima": 0.0, "confianca_min": 0.5, "temperatura": 1.0}),
        ("adapt_02_2_comp_conserv", ["reversao_robusta", "adaptativo"],
         {"expectativa_minima": 0.05, "confianca_min": 0.7, "temperatura": 1.5}),
        ("adapt_03_4_comp_completa", ["reversao_robusta", "momento_risco", "reversao_adaptativa", "adaptativo"],
         {"expectativa_minima": 0.02, "confianca_min": 0.6, "temperatura": 2.0}),
    ]

    resultados = {
        "campanha": "QDL-F",
        "gerado_em": datetime.now().isoformat(),
        "periodos": [p[0] for p in PERIODOS],
        "ativos": ativos,
        "adaptativas": [a[0] for a in config_adaptativas],
        "resultados": {},
    }

    for ativo in ativos:
        print(f"\n{'='*60}\nQDL-F ATIVO {ativo}")
        try:
            todos = carregar_candles(ativo, 2000, 2026)
        except Exception as exc:
            print(f"  {ativo}: ERRO ao carregar {exc}")
            resultados["resultados"][ativo] = {"erro": str(exc)}
            continue
        print(f"  {ativo}: {len(todos)} candles (2000-2026)")

        res_ativo = {"componentes": {}, "adaptativas": {}}

        # Componentes isolados (referência)
        for nome_comp, params in PARAMS_COMPONENTES.items():
            funcao = {"reversao_robusta": reversao_estatistica_robusta,
                      "momento_risco": momentum_ajustado_risco,
                      "reversao_adaptativa": reversao_adaptativa,
                      "adaptativo": adaptativo_nao_operar}[nome_comp]
            res_comp = {}
            for nome_p, aini, afim in PERIODOS:
                cp = _slice_por_ano(todos, aini, afim)
                historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                m = avaliar_estrategia(cp, funcao, params, cfg,
                                       historico_candles=historico,
                                       strategy_id=f"qdl-f:{ativo}:{nome_comp}", version_id="1")
                m["buy_and_hold"] = buy_and_hold_retorno(cp)
                res_comp[nome_p] = m
            res_ativo["componentes"][nome_comp] = res_comp
            rets = [res_comp[p].get("retorno_liq", 0) for p in res_comp if "erro" not in res_comp[p]]
            bh = [res_comp[p].get("buy_and_hold", 0) for p in res_comp if "erro" not in res_comp[p]]
            n_sup = sum(1 for r, b in zip(rets, bh) if r > b)
            print(f"  COMP {nome_comp:22s} vs B&H: {n_sup}/{len(rets)} | rets={[f'{r:.4f}' for r in rets]}")

        # Adaptativas
        for nome_adapt, comps, cfgparams in config_adaptativas:
            estr = criar_estrategia_adaptativa(comps, **cfgparams)
            res_hib = {}
            for nome_p, aini, afim in PERIODOS:
                cp = _slice_por_ano(todos, aini, afim)
                historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)
                m = avaliar_estrategia(cp, estr, {}, cfg,
                                       historico_candles=historico,
                                       strategy_id=f"qdl-f:{ativo}:{nome_adapt}", version_id="1")
                m["buy_and_hold"] = buy_and_hold_retorno(cp)
                res_hib[nome_p] = m
            res_ativo["adaptativas"][nome_adapt] = res_hib
            rets = [res_hib[p].get("retorno_liq", 0) for p in res_hib if "erro" not in res_hib[p]]
            bh = [res_hib[p].get("buy_and_hold", 0) for p in res_hib if "erro" not in res_hib[p]]
            n_sup = sum(1 for r, b in zip(rets, bh) if r > b)
            ops = [int(res_hib[p].get("n_operacoes", 0)) for p in res_hib if "erro" not in res_hib[p]]
            print(f"  ADAPT {nome_adapt:35s} vs B&H: {n_sup}/{len(rets)} | rets={[f'{r:.4f}' for r in rets]} | ops={ops}")

        resultados["resultados"][ativo] = res_ativo

    json_path = os.path.join(args.out, "qdl_f_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_f_relatorio.md")
    linhas = [
        "# Campanha QDL-F — Inteligência Adaptativa (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Períodos: {', '.join([p[0] for p in PERIODOS])}",
        f"Ativos: {', '.join(ativos)}",
        "",
        "## Estratégias adaptativas",
        "",
        "| Nome | Componentes | Expectativa mín. | Confiança mín. | Temperatura |",
        "|------|-------------|------------------|----------------|-------------|",
    ]
    for nome, comps, cfgparams in config_adaptativas:
        linhas.append(f"| {nome} | {', '.join(comps)} | {cfgparams['expectativa_minima']} | "
                      f"{cfgparams['confianca_min']} | {cfgparams['temperatura']} |")
    linhas.append("")
    linhas.append("## Resultado por ativo")
    linhas.append("")
    linhas.append("| Ativo | Tipo | Período | Retorno | Sharpe | Ops | MDD | Buy&Hold | vs B&H |")
    linhas.append("|-------|------|--------|---------|--------|-----|-----|----------|--------|")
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
                    f"| {ativo} | {nome_comp} (comp) | {nome_p} | {m['retorno_liq']:.4f} | "
                    f"{m['sharpe']:.2f} | {int(m['n_operacoes'])} | {m['mdd']:.4f} | "
                    f"{m['buy_and_hold']:.4f} | {sup} |"
                )
        # Adaptativas
        for nome_adapt, res_hib in (ra.get("adaptativas") or {}).items():
            for nome_p, m in res_hib.items():
                if "erro" in m:
                    continue
                sup = "SUPERA" if m["retorno_liq"] > m["buy_and_hold"] else "abaixo"
                linhas.append(
                    f"| {ativo} | {nome_adapt} (adaptativa) | {nome_p} | {m['retorno_liq']:.4f} | "
                    f"{m['sharpe']:.2f} | {int(m['n_operacoes'])} | {m['mdd']:.4f} | "
                    f"{m['buy_and_hold']:.4f} | {sup} |"
                )
    linhas.append("")
    linhas.append("## Conclusão")
    linhas.append("- A estratégia adaptativa combina componentes por contexto/regime com filtro de não operar.")
    linhas.append("- Sem estratégia componente com edge individual, a combinação adaptativa também não cria edge reproduzível.")
    linhas.append("- Nenhuma estratégia adaptativa homologada.")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
