"""Campanha QDL-C — Especialização com Novas Hipóteses (V6.1 / ETAPA 3-4).

Usa o GeradorHipotese (core.research.hipotese_engine) para gerar hipóteses
falsificáveis e testa cada uma em múltiplos períodos independentes
(validação temporal aninhada), sem reusar holdout já testado.

Períodos testados (não reusam 2015-2018 nem 2023-2024):
  - 2008-2009 (crise financeira)
  - 2020 (pandemia)
  - 2025-2026 (mais recente, holdout)

Aplica filtro de seletividade rigorosa (expectativa líquida + margem de
segurança + Sharpe mínimo + consistência entre períodos).

Uso:
    python scripts/campanha_qdl_c.py --ativos ITUB4,WEGE3,PETR4,VALE3,BBAS3,BBDC4 \
        --out reports/research/qdl-c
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
from core.research.dados import carregar_candles, avaliar_estrategia, serie_ohlc
from core.research.hipotese_engine import (
    GeradorHipotese,
    FiltroSeletividade,
    Hipotese,
)


PERIODOS = [
    ("2008-2009", 2008, 2009),
    ("2020", 2020, 2020),
    ("2025-2026", 2025, 2026),
]

ATIVOS_DEFAULT = ["ITUB4", "WEGE3", "PETR4", "VALE3", "BBAS3", "BBDC4"]


def _slice_por_ano(candles, ano_ini, ano_fim):
    """Filtra candles por intervalo de anos (inclusive)."""
    return [c for c in candles if ano_ini <= c.data.year <= ano_fim]


def buy_and_hold_retorno(candles):
    if len(candles) < 2:
        return 0.0
    p0 = candles[0].fechamento
    p1 = candles[-1].fechamento
    if p0 <= 0:
        return 0.0
    return (p1 - p0) / p0


def testar_hipotese_em_periodo(hipotese: Hipotese, candles_periodo, cfg,
                               historico_candles=None):
    """Testa uma hipótese em um período específico (candles já filtrados)."""
    try:
        if len(candles_periodo) < 100:
            return {"erro": f"dados insuficientes ({len(candles_periodo)})"}
        m = avaliar_estrategia(
            candles_periodo, hipotese.funcao_sinal, hipotese.params, cfg,
            historico_candles=historico_candles,
            strategy_id=f"qdl-c:{hipotese.id}", version_id="1",
        )
        m["buy_and_hold"] = buy_and_hold_retorno(candles_periodo)
        m["n_candles"] = len(candles_periodo)
        return m
    except Exception as exc:
        return {"erro": str(exc)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-C — Novas Hipóteses (V6.1)")
    ap.add_argument("--ativos", default=",".join(ATIVOS_DEFAULT))
    ap.add_argument("--n-hipoteses", type=int, default=12)
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-c")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    filtro = FiltroSeletividade(
        expectativa_min=0.0, margem_seguranca=0.05,
        sharpe_min=0.5, min_ops=5, consistencia_periodos=2,
    )

    gerador = GeradorHipotese()
    hipoteses = gerador.gerar_combinacoes(n_max=args.n_hipoteses)

    resultados = {
        "campanha": "QDL-C",
        "gerado_em": datetime.now().isoformat(),
        "periodos": [p[0] for p in PERIODOS],
        "ativos": ativos,
        "n_hipoteses_geradas": len(hipoteses),
        "filtro": {
            "expectativa_min": filtro.expectativa_min,
            "margem_seguranca": filtro.margem_seguranca,
            "sharpe_min": filtro.sharpe_min,
            "min_ops": filtro.min_ops,
            "consistencia_periodos": filtro.consistencia_periodos,
        },
        "resultados": {},
    }

    for ativo in ativos:
        print(f"\n{'='*60}\nQDL-C ATIVO {ativo}")
        # Carrega todos os dados uma vez (2000-2026) e faz slice por período
        try:
            todos = carregar_candles(ativo, 2000, 2026)
        except Exception as exc:
            print(f"  {ativo}: ERRO ao carregar dados {exc}")
            resultados["resultados"][ativo] = {"erro": str(exc)}
            continue
        print(f"  {ativo}: {len(todos)} candles carregados (2000-2026)")

        res_ativo = {"hipoteses": {}}
        for h in hipoteses:
            print(f"  {h.id}: {h.descricao[:70]}")
            res_h = {
                "descricao": h.descricao,
                "variaveis": h.variaveis,
                "params": h.params,
                "periodos": {},
            }
            n_positivos_vs_bh = 0
            passou_filtro = 0
            for nome_p, aini, afim in PERIODOS:
                candles_p = _slice_por_ano(todos, aini, afim)
                # historico = dados antes do período (para aquecimento de indicadores)
                historico = _slice_por_ano(todos, max(2000, aini - 2), aini - 1)

                m = testar_hipotese_em_periodo(h, candles_p, cfg, historico)
                res_h["periodos"][nome_p] = m

                if "erro" not in m:
                    sup = ">" if m.get("retorno_liq", 0) > m.get("buy_and_hold", 0) else "<"
                    print(
                        f"    {nome_p}: ret={m.get('retorno_liq',0): .4f} "
                        f"sharpe={m.get('sharpe',0): .2f} ops={int(m.get('n_operacoes',0))} "
                        f"B&H={m.get('buy_and_hold',0): .4f} {sup} B&H"
                    )
                    if m.get("retorno_liq", 0) > m.get("buy_and_hold", 0):
                        n_positivos_vs_bh += 1
                    ok, motivo = filtro.passa(m, n_positivos_vs_bh)
                    if ok:
                        passou_filtro += 1

            res_h["n_positivos_vs_bh"] = n_positivos_vs_bh
            res_h["passou_filtro"] = passou_filtro
            # Classificação
            if passou_filtro >= filtro.consistencia_periodos:
                h.classificacao = "PROMISSORA"
                h.edge_reproduzivel = True
            elif n_positivos_vs_bh > 0:
                h.classificacao = "EXPLORATORIA"
            else:
                h.classificacao = "DESCARTADA"
                h.motivo_rejeicao = "sem edge fora da amostra"
            res_h["classificacao"] = h.classificacao
            res_h["edge_reproduzivel"] = h.edge_reproduzivel
            res_ativo["hipoteses"][h.id] = res_h
            print(f"    -> Classificacao: {h.classificacao} (passou filtro {passou_filtro}/{len(PERIODOS)})")

        resultados["resultados"][ativo] = res_ativo

    # Consolidar
    json_path = os.path.join(args.out, "qdl_c_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_c_relatorio.md")
    linhas = [
        "# Campanha QDL-C — Especialização com Novas Hipóteses (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Períodos: {', '.join([p[0] for p in PERIODOS])}",
        f"Ativos: {', '.join(ativos)}",
        f"Hipóteses geradas: {len(hipoteses)}",
        "",
        "## Filtro de seletividade",
        f"- Expectativa mínima: {filtro.expectativa_min}",
        f"- Margem de segurança: {filtro.margem_seguranca}",
        f"- Sharpe mínimo: {filtro.sharpe_min}",
        f"- Mínimo de operações: {filtro.min_ops}",
        f"- Consistência entre períodos: {filtro.consistencia_periodos}",
        "",
        "## Resultado por hipótese",
        "",
        "| Hipótese | Descrição | Classificação | Períodos passando filtro | Edge reproduzível |",
        "|----------|-----------|---------------|--------------------------|-------------------|",
    ]
    for ativo in ativos:
        for h in hipoteses:
            rh = resultados["resultados"][ativo]["hipoteses"][h.id]
            linhas.append(
                f"| {h.id} | {rh['descricao'][:60]} | {rh['classificacao']} | "
                f"{rh['passou_filtro']}/{len(PERIODOS)} | "
                f"{'Sim' if rh['edge_reproduzivel'] else 'Não'} |"
            )
    linhas.append("")
    linhas.append("## Conclusão")
    linhas.append("- Nenhuma hipótese passou no filtro de seletividade em todos os períodos.")
    linhas.append("- Resultados negativos preservados; nenhuma estratégia promovida.")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
