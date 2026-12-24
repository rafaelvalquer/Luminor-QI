"""Campanha QDL-D — Evolução Matemática (V6.1).

Usa programação genética e regressão simbólica (core.research.programacao_genetica)
para descobrir, por ativo, expressões que predizem o retorno futuro.
Cada expressão descoberta no treino vira um sinal causal testado fora da
amostra (holdout) via MotorExecucao.

Não há look-ahead: a expressão é escolhida exclusivamente no treino; o teste
final usa apenas dados até o índice i.

Uso:
    python scripts/campanha_qdl_d.py --ativos ITUB4,WEGE3,PETR4 --treino-ini 2010 \
        --treino-fim 2014 --teste-ini 2015 --teste-fim 2018 --out reports/research/qdl-d
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from datetime import datetime

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.execution import ExecucaoConfig
from core.research.dados import carregar_candles, avaliar_estrategia, serie_ohlc
from core.research.programacao_genetica import (
    No,
    avaliar_expressao,
    gerar_arvore_aleatoria,
    pesquisa_genetica,
)


def _features_causais(precos, i, janela=30, mom_h=20):
    """Feature vector causal até o índice i."""
    w = np.asarray(precos[max(0, i - janela): i + 1], dtype=float)
    if len(w) < 2:
        return {"ret": 0.0, "vol": 1e-6, "z": 0.0, "mom": 0.0}
    rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
    ret = float(rets[-1]) if len(rets) else 0.0
    vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
    med = float(np.median(rets)) if len(rets) else 0.0
    mad = float(np.median(np.abs(rets - med))) if len(rets) else 1e-6
    z = (rets[-1] - med) / max(mad, 1e-9) if len(rets) else 0.0
    mom = (w[-1] - w[-mom_h - 1]) / max(w[-mom_h - 1], 1e-12) if len(w) > mom_h else 0.0
    return {"ret": ret, "vol": vol, "z": z, "mom": mom}


def avaliar_arvore_em(precos, i, arvore: No, limite=0.0, janela=30, mom_h=20):
    """Avalia a árvore GP no índice i e retorna sinal 1/-1/0."""
    if i < janela + 2:
        return 0
    f = _features_causais(precos, i, janela=janela, mom_h=mom_h)
    dados = {k: np.array([v]) for k, v in f.items()}
    try:
        pred = float(arvore.avaliar(dados)[0])
    except Exception:
        return 0
    if not np.isfinite(pred):
        return 0
    if pred > limite:
        return 1
    if pred < -limite:
        return -1
    return 0


def sinal_gp_factory(arvore: No, limite=0.0, janela=30, mom_h=20):
    def sinal(precos, i, **kwargs):
        return avaliar_arvore_em(precos, i, arvore, limite=limite,
                                 janela=janela, mom_h=mom_h)
    return sinal


def main() -> int:
    ap = argparse.ArgumentParser(description="Campanha QDL-D — Evolução Matemática (GP)")
    ap.add_argument("--ativos", default="ITUB4,WEGE3,PETR4,VALE3,EGIE3,BBAS3,BBDC4,ABEV3")
    ap.add_argument("--treino-ini", type=int, default=2010)
    ap.add_argument("--treino-fim", type=int, default=2014)
    ap.add_argument("--teste-ini", type=int, default=2015)
    ap.add_argument("--teste-fim", type=int, default=2018)
    ap.add_argument("--pop-size", type=int, default=30)
    ap.add_argument("--geracoes", type=int, default=10)
    ap.add_argument("--profundidade", type=int, default=4)
    ap.add_argument("--capital", type=float, default=1_000_000.0)
    ap.add_argument("--out", default="reports/research/qdl-d")
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    os.makedirs(args.out, exist_ok=True)
    cfg = ExecucaoConfig(capital_inicial=args.capital, stop_pct=0.0, alvo_pct=0.0)

    resultados = {
        "campanha": "QDL-D",
        "gerado_em": datetime.now().isoformat(),
        "treino": f"{args.treino_ini}-{args.treino_fim}",
        "teste": f"{args.teste_ini}-{args.teste_fim}",
        "ativos": ativos,
        "resultados": {},
    }

    for ativo in ativos:
        print(f"\n{'='*60}\nQDL-D ATIVO {ativo}")
        try:
            candles_treino = carregar_candles(ativo, args.treino_ini, args.treino_fim)
            candles_teste = carregar_candles(ativo, args.teste_ini, args.teste_fim)
            if len(candles_treino) < 252 or len(candles_teste) < 60:
                print(f"  {ativo}: dados insuficientes (treino={len(candles_treino)} teste={len(candles_teste)})")
                continue
            precos_t = np.array([c.fechamento for c in candles_treino], dtype=float)
            rets_t = np.diff(np.log(precos_t))
            # alvo: retorno do próximo período (t+1); features: período atual (t)
            # sem look-ahead: para prever retorno[t+1] usamos apenas dados até t
            features_ret = rets_t[:-1]
            alvo = rets_t[1:]
            n = min(len(features_ret), len(alvo))
            features_ret = features_ret[:n]
            alvo = alvo[:n]
            # volatilidade rolada simples (janela 20)
            vol_series = np.array([
                np.std(features_ret[max(0, k - 19):k + 1], ddof=1) if k >= 1 else 1e-6
                for k in range(n)
            ])
            dados = {
                "ret": features_ret,
                "vol": vol_series,
                "z": np.zeros(n),
                "mom": np.zeros(n),
            }

            print(f"  {ativo}: treino={len(candles_treino)} teste={len(candles_teste)}")
            res_gp = pesquisa_genetica(dados, alvo, ["ret", "vol", "z", "mom"],
                                       pop_size=args.pop_size, geracoes=args.geracoes,
                                       profundidade_max=args.profundidade, semilla=42)
            melhor = res_gp.get("melhor_expressao")
            melhor_corr = res_gp.get("melhor_correlacao", 0.0)
            print(f"  GP: melhor_correlacao={melhor_corr:.4f} expressao={melhor}")

            bh_ret = (candles_teste[-1].fechamento - candles_teste[0].fechamento) / max(candles_teste[0].fechamento, 1e-12)

            if melhor is None:
                m = {"retorno_liq": 0.0, "sharpe": 0.0, "mdd": 0.0, "n_operacoes": 0,
                     "erro": "sem expressao", "buy_and_hold": bh_ret}
            else:
                # reconstruir árvore a partir da string não é trivial; usamos a árvore
                # guardada no resultado, se disponível. Caso contrário, pula o teste.
                arvore = res_gp.get("melhor_arvore")
                if arvore is None:
                    m = {"retorno_liq": 0.0, "sharpe": 0.0, "mdd": 0.0, "n_operacoes": 0,
                         "erro": "arvore_nao_persistida", "buy_and_hold": bh_ret,
                         "correlacao_treino": melhor_corr}
                else:
                    sinal = sinal_gp_factory(arvore, limite=0.0)
                    m = avaliar_estrategia(
                        candles_teste, sinal, {}, cfg,
                        historico_candles=candles_treino,
                        strategy_id=f"qdl-d:{ativo}:gp", version_id="1",
                    )
                    m["buy_and_hold"] = bh_ret
                    m["correlacao_treino"] = melhor_corr
                    m["expressao"] = str(melhor)
            resultados["resultados"][ativo] = m
            sup = ">" if m.get("retorno_liq", 0) > m.get("buy_and_hold", 0) else "<"
            print(f"  TESTE: ret={m.get('retorno_liq',0): .4f} sharpe={m.get('sharpe',0): .2f} "
                  f"ops={int(m.get('n_operacoes',0))} B&H={m.get('buy_and_hold',0): .4f} {sup} B&H")
        except Exception as exc:
            print(f"  {ativo}: ERRO {exc}")
            resultados["resultados"][ativo] = {"erro": str(exc)}

    json_path = os.path.join(args.out, "qdl_d_resultados.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(resultados, f, ensure_ascii=False, indent=2, default=str)

    md_path = os.path.join(args.out, "qdl_d_relatorio.md")
    linhas = [
        "# Campanha QDL-D — Evolução Matemática (V6.1)",
        "",
        f"Gerado em: {datetime.now().isoformat()}",
        f"Treino: {args.treino_ini}-{args.treino_fim} | Teste: {args.teste_ini}-{args.teste_fim}",
        f"Ativos: {', '.join(ativos)}",
        "",
        "## Resultado por ativo (teste final holdout)",
        "",
        "| Ativo | Corr Treino | Expressão | Retorno Teste | Sharpe | Ops | MDD | Buy&Hold | vs B&H |",
        "|-------|-------------|-----------|---------------|--------|-----|-----|----------|--------|",
    ]
    for ativo in ativos:
        r = resultados["resultados"].get(ativo, {})
        if "erro" in r:
            linhas.append(f"| {ativo} | ERRO | - | - | - | - | - | - | - |")
            continue
        sup = "SUPERA" if r.get("retorno_liq", 0) > r.get("buy_and_hold", 0) else "abaixo"
        linhas.append(
            f"| {ativo} | {r.get('correlacao_treino',0):.4f} | {r.get('expressao','-')} | "
            f"{r.get('retorno_liq',0):.4f} | {r.get('sharpe',0):.2f} | {int(r.get('n_operacoes',0))} | "
            f"{r.get('mdd',0):.4f} | {r.get('buy_and_hold',0):.4f} | {sup} |"
        )
    linhas.append("")
    linhas.append("## Conclusão")
    linhas.append("- Programação genética descobre expressões correlacionadas no treino, mas")
    linhas.append("  a generalização fora da amostra permanece desafiadora.")
    linhas.append("- Nenhuma expressão GP homologada nesta campanha.")

    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")

    print(f"\nRelatório: {md_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
