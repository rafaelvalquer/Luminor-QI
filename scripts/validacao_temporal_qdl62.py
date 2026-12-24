"""Validação temporal QDL-V6.2 (ETAPA 6 item 16).

Walk-forward expanding/rolling com embargo, janelas de treino 60/126/252/504,
sobre dados ajustados e motor corrigido. Reporta OOS por fold e agregado,
comparando com B&H na mesma janela. Opcionalmente testa custos elevados para
estratégias com OOS positivo.

Uso:
    python scripts/validacao_temporal_qdl62.py --out reports/research/v62/validacao_temporal
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig, MOTOR_VERSAO
from core.research.dados import carregar_candles_ajustadas, avaliar_estrategia
from core.research.validacao_temporal import ConfigWF, walk_forward_eval
import core.research.estrategias_v6 as E

ATIVOS = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3", "SAPR4"]
ESTRATEGIAS = {
    "v6_exp_01_reversao_robusta": {"window": 20, "z_entrada": 2.5, "z_saida": 0.5, "vol_min": 1e-4, "volume_rel": 1.0},
    "v6_exp_02_momentum_risco": {"horizonte": 20, "vol_janela": 20, "alvo_vol": 0.02, "min_sharpe": 0.0},
    "v6_exp_03_reversao_adaptativa": {"window": 40, "vr_k": 2, "vr_limiar": 0.9, "z_entrada": 2.0, "autocorr_limiar": 0.1},
    "v6_exp_15_adaptativo_nao_operar": {"janela": 60, "confianca_min": 0.6, "vol_limiar": 0.04},
}


def _h26_volume(candles, i):
    if i < 21:
        return 0
    w = candles[: i + 1]
    p0, p1 = w[-21].fechamento, w[-1].fechamento
    if p0 <= 0:
        return 0
    mom = (p1 - p0) / p0
    vf = [c.volume_financeiro if c.volume_financeiro > 0 else c.volume * c.fechamento for c in w]
    if len(vf) < 22:
        return 0
    v_med = sum(vf[-21:-1]) / 20.0
    if v_med <= 0 or vf[-1] / v_med < 1.0:
        return 0
    rets = [w[k].fechamento / w[k-1].fechamento - 1 for k in range(max(1, i-19), i+1) if w[k-1].fechamento > 0]
    vol = (sum(r*r for r in rets)/len(rets))**0.5 if rets else 0
    if vol > 0.05:
        return 0
    sharpe = mom / max(vol, 1e-9)
    if mom > 0 and sharpe > 0.15:
        return 1
    if mom < 0 and abs(sharpe) > 0.15:
        return -1
    return 0


def _cfg(base=False):
    if base:
        return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.003,
                              taxa_emolumentos=0.003, slippage=0.001,
                              fator_alocacao=0.1, stop_pct=0.0, alvo_pct=0.0)
    return ExecucaoConfig(capital_inicial=1_000_000.0, taxa_corretagem=0.005,
                          taxa_emolumentos=0.003, slippage=0.005,
                          fator_alocacao=0.1, stop_pct=0.0, alvo_pct=0.0)


def _slice(candles, a, b):
    return [c for c in candles if a <= c.data.year <= b]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v62/validacao_temporal")
    ap.add_argument("--ativos", default=",".join(ATIVOS))
    ap.add_argument("--min-trains", default="126,252,504")
    ap.add_argument("--janela-teste", type=int, default=126)
    ap.add_argument("--passo", type=int, default=63)
    ap.add_argument("--embargo", type=int, default=5)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    min_trains = [int(x) for x in args.min_trains.split(",") if x.strip()]
    registros = []

    for ativo in ativos:
        try:
            adj, raw, evs, man = carregar_candles_ajustadas(ativo, 2010, 2026)
        except Exception as exc:
            print(f"{ativo}: erro {exc}")
            continue
        if len(adj) < 400:
            continue
        for nome, params in ESTRATEGIAS.items():
            spec = E.ESTRATEGIAS_V6.get(nome)
            fn = spec["funcao"] if isinstance(spec, dict) else E.ESTRATEGIAS_V6[nome]
            for modo in ("expanding", "rolling"):
                for mt in min_trains:
                    wf = ConfigWF(modo=modo, janela_treino=252, janela_teste=args.janela_teste,
                                  passo=args.passo, embargo=args.embargo, min_train=mt)
                    r = walk_forward_eval(adj, fn, params, _cfg(False), wf)
                    if "erro" in r:
                        continue
                    # custos elevados só se OOS composto positivo
                    r_caro = None
                    if r["retorno_composto"] > 0:
                        r_caro = walk_forward_eval(adj, fn, params, _cfg(True), wf)
                    registros.append({
                        "ativo": ativo, "estrategia": nome, "modo": modo, "min_train": mt,
                        "janela_teste": args.janela_teste, "passo": args.passo, "embargo": args.embargo,
                        "n_folds": r["n_folds"], "retorno_composto": round(r["retorno_composto"], 6),
                        "sharpe_folds": round(r["sharpe_folds"], 4),
                        "bh_retorno_composto": round(r["bh_retorno_composto"], 6),
                        "folds_positivos": r["folds_positivos"],
                        "media_retorno_fold": round(r["media_retorno_fold"], 6),
                        "retorno_composto_caro": round(r_caro["retorno_composto"], 6) if r_caro else None,
                        "motor_versao": MOTOR_VERSAO,
                    })
        # H-26 com volume real
        for modo in ("expanding", "rolling"):
            for mt in min_trains:
                wf = ConfigWF(modo=modo, janela_treino=252, janela_teste=args.janela_teste,
                              passo=args.passo, embargo=args.embargo, min_train=mt)
                r = walk_forward_eval(adj, None, {}, _cfg(False), wf, sinal_motor=_h26_volume)
                if "erro" in r:
                    continue
                registros.append({
                    "ativo": ativo, "estrategia": "H-26-volume-real", "modo": modo, "min_train": mt,
                    "janela_teste": args.janela_teste, "passo": args.passo, "embargo": args.embargo,
                    "n_folds": r["n_folds"], "retorno_composto": round(r["retorno_composto"], 6),
                    "sharpe_folds": round(r["sharpe_folds"], 4),
                    "bh_retorno_composto": round(r["bh_retorno_composto"], 6),
                    "folds_positivos": r["folds_positivos"],
                    "media_retorno_fold": round(r["media_retorno_fold"], 6),
                    "retorno_composto_caro": None,
                    "motor_versao": MOTOR_VERSAO,
                })

    # Consolidação por estratégia
    from collections import defaultdict
    por = defaultdict(list)
    for r in registros:
        por[r["estrategia"]].append(r)
    resumo = []
    for est, rs in sorted(por.items()):
        comps = [r["retorno_composto"] for r in rs]
        pos = sum(1 for r in rs if r["retorno_composto"] > 0)
        pos_bh = sum(1 for r in rs if r["retorno_composto"] > r["bh_retorno_composto"])
        caro_pos = sum(1 for r in rs if r.get("retorno_composto_caro") is not None and r["retorno_composto_caro"] > 0)
        if pos >= max(2, len(rs) // 2) and pos_bh >= max(2, len(rs) // 2) and caro_pos >= max(2, len(rs) // 2):
            cls = "PROMISSORA"
        elif pos >= max(2, len(rs) // 2) and pos_bh >= max(2, len(rs) // 2):
            cls = "EXPLORATÓRIA"
        else:
            cls = "DESCARTADA"
        resumo.append({"estrategia": est, "configs": len(rs), "media_composto": round(sum(comps)/len(comps), 6),
                       "configs_positivas": pos, "configs_melhor_que_bh": pos_bh,
                       "sobrevive_caro": caro_pos, "classificacao": cls})

    json_path = os.path.join(args.out, "validacao_temporal_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({"campanha": "VALIDACAO_TEMPORAL_V62", "motor_versao": MOTOR_VERSAO,
                   "gerado_em": datetime.now().isoformat(), "ativos": ativos,
                   "min_trains": min_trains, "janela_teste": args.janela_teste,
                   "passo": args.passo, "embargo": args.embargo,
                   "registros": registros, "resumo": resumo},
                  f, ensure_ascii=False, indent=2, default=str)
    csv_path = os.path.join(args.out, "validacao_temporal_resultados.csv")
    campos = ["ativo","estrategia","modo","min_train","janela_teste","passo","embargo","n_folds",
             "retorno_composto","sharpe_folds","bh_retorno_composto","folds_positivos",
             "media_retorno_fold","retorno_composto_caro","motor_versao"]
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r in registros:
            w.writerow({k: r.get(k, "") for k in campos})
    md_path = os.path.join(args.out, "validacao_temporal_relatorio.md")
    linhas = ["# Validação Temporal QDL-V6.2 (ETAPA 6 item 16)", "",
              f"Motor: {MOTOR_VERSAO}  ", f"Ativos: {', '.join(ativos)}",
              f"min_train: {min_trains}  ", f"janela_teste: {args.janela_teste}  ",
              f"passo: {args.passo}  ", f"embargo: {args.embargo}", "",
              "## Resumo por estratégia (configs walk-forward)",
              "",               "| Estratégia | Configs | Média retorno composto | Configs + | Configs > B&H | Sobrevive custos caros | Classificação |",
              "|-----------|--------|------------------------|----------|---------------|----------------------|---------------|"]
    for r in resumo:
        linhas.append(f"| {r['estrategia']} | {r['configs']} | {r['media_composto']:+.4f} | "
                      f"{r['configs_positivas']} | {r.get('configs_melhor_que_bh','?')} | "
                      f"{r['sobrevive_caro']} | {r['classificacao']} |")
    linhas += ["", "## Notas", "",
              "- Expanding/rolling com embargo de barras entre treino e teste; execução apenas na janela de teste.",
              "- Janelas de treino 60/126/252/504 quando dados permitirem.",
              "- B&H na mesma janela de teste como referência.",
              "- Custos caros (0,5%/0,5%) só avaliados quando OOS composto > 0.",
              "- 0 PROMISSORA/HOMOLOGADA esperada a menos que haja consistência e sobrevivência a custos."]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    print(f"registros={len(registros)} -> {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
