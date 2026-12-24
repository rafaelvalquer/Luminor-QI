"""CAMP-CA-D — Decomposicao da perda da carteira 20 ativos (P36 / -98.39%).

Objetivo: quantificar quanto da perda da estrategia (momentum 60, integral com
custos) decrescue de: (a) spikes de evento corporativo NAO ajustado, (b) custos,
(c) turnover, (d) comportamento real da estrategia. Usa o detector (hipoteses) para
construir uma versao 'ajustada por hipotese' dos spikes e compara, isolando o efeito.
NAO confirma eventos; e cenario hipotetico para decomposicao.
"""
from __future__ import annotations

import argparse
import os
import sys
import json

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.research.dados import carregar_candles
from core.corporate_actions.anomaly_detection import detectar_anomalias, estimar_fator_evento
from core.benchmark.execucao import backtest_causal


def _painel(ativos, ini, fim):
    serias = {}
    for a in ativos:
        try:
            cs = carregar_candles(a, ini, fim)
        except Exception:
            continue
        if not cs:
            continue
        s = pd.Series({c.data: float(c.fechamento) for c in cs}, dtype=float).sort_index()
        if len(s) >= 150:
            serias[a] = s
    return pd.DataFrame(serias).sort_index() if serias else pd.DataFrame()


def _ajustar_hipoteses(precos: pd.DataFrame, limiar: float = 0.40) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Ajusta (hipotetico) spikes por fator estimado, com a DIRECAO correta.

    Para um desdobramento (queda, r<0, F=1/(1+r)>1): P_ajustado = P_bruto * F a
    partir do evento (preserva o preco; ex. SAPR4 4.94*3=14.82). Para bonificacao
    (subida, r>0, F=1+r): P_ajustado = P_bruto / F a partir do evento (retorna ao
    nivel anterior). Aplicar retroativamente e alternativa equivalente (dividir
    precos anteriores por F). NAO confirma eventos; NAO altera quedas legitimas
    fora de fatores comuns.
    Retorna (precos_ajustados, tabela_de_eventos).
    """
    aj = precos.copy()
    aj.index = pd.to_datetime(aj.index)
    det = detectar_anomalias(aj, limiar_ret=limiar)
    evs = []
    if len(det) == 0:
        return aj, pd.DataFrame(columns=["ativo", "data", "retorno", "fator", "status"])
    for _, r in det.iterrows():
        F = r.get("fator_estimado")
        if F is None or not np.isfinite(F) or F <= 0 or F == 1:
            continue
        col = r["ativo"]
        if col not in aj.columns:
            continue
        d = pd.Timestamp(r["data"])
        if d not in aj.index:
            continue
        ret = float(r["retorno"])
        # direcao: queda (desdobramento) -> multiplica post por F; subida (bonif) -> divide
        if ret < 0:
            aj.loc[aj.index >= d, col] = aj.loc[aj.index >= d, col] * F
        else:
            aj.loc[aj.index >= d, col] = aj.loc[aj.index >= d, col] / F
        evs.append({"ativo": col, "data": str(d.date()), "retorno": r["retorno"],
                  "fator": F, "status": "HIPOTESE"})
    return aj, pd.DataFrame(evs)


def _run(P: pd.DataFrame, custo: float, n=60):
    sinal = (P.pct_change(n) > 0).astype(float)
    r = backtest_causal(P, sinal, custo=custo, taxa_caixa_aa=None, lag=1, slippage=0.0)
    return r


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/research/v72")
    ap.add_argument("--ini", type=int, default=2018)
    ap.add_argument("--fim", type=int, default=2026)
    ap.add_argument("--ativos", default="ITUB4,BBAS3,BBDC4,SANB11,TAEE4,EGIE3,CPFE3,SAPR4,SBSP3,WEGE3,LEVE3,EMBR3,PETR4,VALE3,KLBN4,MDIA3,ABEV3,PSSA3,BBSE3,FLRY3")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    ativos = [a.strip() for a in args.ativos.split(",")]
    P = _painel(ativos, args.ini, args.fim)
    if P.empty:
        print("sem painel")
        return 1
    print(f"painel {P.shape[0]}x{P.shape[1]}")

    # versao raw e versao ajustada por hipoteses de spikes
    adj, evs = _ajustar_hipoteses(P)
    print(f"eventos hipotese aplicados: {len(evs)}")

    r_raw = _run(P, custo=0.002)
    r_adj = _run(adj, custo=0.002)
    acc_raw = float(r_raw.patrimonio.iloc[-1] - 1.0)
    acc_adj = float(r_adj.patrimonio.iloc[-1] - 1.0)
    # custos/turnover: acumular custos
    custos_raw = float(r_raw.custos.sum())
    custos_adj = float(r_adj.custos.sum())
    # decomposicao simplificada: diferenca de patrimonio final / capital
    diff = acc_adj - acc_raw

    print(f"\nAcc raw (custo 20bps): {acc_raw:+.4f}")
    print(f"Acc ajustado-hipoteses: {acc_adj:+.4f}")
    print(f"Delta (efeito eventos hipoteticos): {diff:+.4f}")
    print(f"Custos acum raw/adj: {custos_raw:.2f}/{custos_adj:.2f}")

    doc = os.path.join(args.out, "STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md")
    with open(doc, "w", encoding="utf-8") as f:
        f.write("# STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md — Decomposicao (ETAPA 36)\n\n")
        f.write("Decomposicao da perda da carteira 20 ativos (momentum 60, custo 20bps, "
                "execucao causal). Comparacao raw vs ajustado por HIPOTESES de spikes "
                "(nao confirmados). Nao e validacao final; eventos exigem documentacao.\n\n")
        f.write("| cenario | retorno_accum | custos_acum | eventos_hipotese |\n|---|---|---|---|\n")
        f.write(f"| raw (preco bruto COTAHIST) | {acc_raw:+.4f} | {custos_raw:.2f} | 0 |\n")
        f.write(f"| ajustado por hipoteses de spikes | {acc_adj:+.4f} | {custos_adj:.2f} | {len(evs)} |\n")
        f.write(f"\nDelta (ajuste hipotetico - raw): {diff:+.4f}\n")
        f.write("\nLeitura: se o delta for grande em modulopositivo, uma parte da perda raw "
                "decorre de spikes corporativos nao ajustados; custos/turnover sao reportados "
                "separadamente. Atribuicao exige confirmacao documental e analise de turnover.\n")
    with open(os.path.join(args.out, "ca_decomposicao.json"), "w", encoding="utf-8") as f:
        json.dump({"acc_raw": acc_raw, "acc_adj_hipoteses": acc_adj, "delta": diff,
                "custos_raw": custos_raw, "custos_adj": custos_adj,
                "n_eventos_hipotese": len(evs)}, f, ensure_ascii=False, indent=2, default=float)
    print(f"\n-> {doc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
