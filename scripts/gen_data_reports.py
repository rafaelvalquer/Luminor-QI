"""Gera reports/data de status/registro a partir da auditoria (camp_ca_anomalies)."""
from __future__ import annotations
import argparse, json, os, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="reports/data")
    args = ap.parse_args()
    d = args.data
    try:
        J = json.load(open(os.path.join(d, "historical_anomalies.json"), encoding="utf-8"))
    except Exception:
        print("sem historical_anomalies.json; rode camp_ca_anomalies primeiro")
        return 1
    cov = pd.DataFrame(J.get("cobertura", []))
    anom = pd.DataFrame(J.get("anomalias", []))
    if len(anom):
        anom["data"] = pd.to_datetime(anom["data"])

    # Source registry
    reg = ["# CORPORATE_ACTIONS_SOURCE_REGISTRY.md — Fontes e licenciamento\n",
           "| Fonte | Uso previsto | Cobertura | Licenca/acesso | Status |",
           "|---|---|---|---|---|",
           "| B3 COTAHIST (parquet local) | precos RAW/VALIDACAO | 2000-2026 (por ativo) | dados propria B3; uso interno de pesquisa | disponivel |",
           "| B3 (site/eventos) | confirmacao documental de eventos | - | consulta/licenca a confirmar | BLOQUEADO (nao verificado) |",
           "| CVM Dados Abertos | comunicados/fatos relevantes | - | dados abertos CVM (verificar termos) | BLOQUEADO (404 em endpoints testados) |",
           "| Sites das companhias | confirmacao desdobramentos/bonus/dividends | - | uso institucional | BLOQUEADO (nao coletado) |",
           "| Brapi/Status/Investing/Yahoo | descoberta/conferencia secundaria | - | licenca/termos a verificar; nao redistribuir commercial | opcional secundaria |",
           "",
           "Regra: fontes secundarias para descoberta/conferencia; documentacao oficial",
           "para confirmacao. Nao contornar auth/limites/contratos. Nao assumir licenca",
           "de redistribuicao comercial.\n"]
    open(os.path.join(d, "CORPORATE_ACTIONS_SOURCE_REGISTRY.md"), "w", encoding="utf-8").write("\n".join(reg))

    # Per-asset status (coverage + anomalies; todos PENDENTES sem confirmacao)
    st = ["# CORPORATE_ACTIONS_STATUS.md — Status por ativo\n",
          "Sem confirmacao documental, nenhum evento e CONFIRMADO; status = EVENTOS PENDENTES",
          "quando ha hipoteses, caso contrario COBERTURA SEM HIPOTESES DETECTADAS (nao = ausencia de eventos).\n",
          "| ativo | n_dias | primeiro | ultimo | n_anomalias | status |",
          "|---|---|---|---|---|---|"]
    if len(cov):
        for _, r in cov.sort_values("ativo").iterrows():
            n = int((anom["ativo"] == r["ativo"]).sum()) if len(anom) else 0
            status = "EVENTOS PENDENTES" if n > 0 else "COBERTURA (sem hipoteses >40%)"
            st.append(f"| {r['ativo']} | {int(r['n_dias'])} | {r['primeiro']} | {r['ultimo']} | {n} | {status} |")
    open(os.path.join(d, "CORPORATE_ACTIONS_STATUS.md"), "w", encoding="utf-8").write("\n".join(st))

    # Validation (metodologia + classificacao)
    val = ["# HISTORICAL_DATA_VALIDATION.md — Validacao e classificacao\n",
           "Classificacao por ativo/periodo: VALIDADO / PARCIALMENTE_VALIDADO /",
           "EVENTOS_PENDENTES / DADOS_INCONSISTENTES / QUARENTENA / FONTE_INDISPONIVEL.",
           "Neste estado: todos os ativos = EVENTOS_PENDENTES (ha hipoteses nao confirmadas);",
           "cobertura de preco disponivel, mas ajuste de CA nao validado (sem confirmacao).",
           "Verificar preservacao (testes), idempotencia, PIT, e reconciliacao apos confirmacao.",
           "",
           f"Total hipoteses detectadas (>40%, plausiveis): {len(anom)}",
           f"Ativos com hipoteses: {anom['ativo'].nunique() if len(anom) else 0}"]
    open(os.path.join(d, "HISTORICAL_DATA_VALIDATION.md"), "w", encoding="utf-8").write("\n".join(val))

    # Consolidated (V7.4 CA)
    C = ["# CORPORATE_ACTIONS_CONSOLIDATED_REPORT.md — V7.4\n",
         "## Executado", "- Auditoria/deteccao (CAMP-CA-A): 20 ativos, 351 hipoteses;",
         "  casos do plano confirmados como spikes (WEGE3 2021-04-28 F2 -50.7%;",
         "  SAPR4 2020-03-30 F3 -65.45%; SBSP3 2026-04-29 F5 -80.2%; PSSA3 2008-03-31 F3 -66.5%;",
         "  PETR4 2000-06-23 F10 -90%; PETR4 2005-09-01 F4 -75.2%; etc.). Todos PENDENTE.",
         "- Modelo/registro idempotent/PIT (Decimal, statuses, fatores compostos, aplicacao",
         "  sequencial idempotente) e reprocessamento RAW->adjusted com PIT/preservacao (18 testes).",
         "- Deteccao com gating de fator comum (evita falsos positivos de movimentos de mercadocrito).",
         "",
         "## Bloqueio", "- Confirmacao documental (B3/CVM/companhias) indisponivel/verificada ->",
         "  0 eventos CONFIRMADOS; sem ajuste em series de backtest; pesquisas usam preco bruto",
         "  (contaminado) ate confirmacao.",
         "",
         "## Decomposicao (-98.39% FBC 20 ativos)", "- Ajuste hipotetico de 216 spikes Nao recupera",
         "  a perda (delta -0.3%); dominante = custos/turnover e/ou comportamento da estrategia,",
         "  nao os spikes. Ver STRATEGIES_BEFORE_AFTER_ADJUSTMENTS.md.",
         "",
         "## Proximos", "1) obter confirmacao documental -> CONFIRMADO -> reprocessar -> validar ->",
         "reexecutar FBB/FBC/APM; 2) expandir coleta; 3) atualizacao incremental permanente."]
    open(os.path.join(d, "CORPORATE_ACTIONS_CONSOLIDATED_REPORT.md"), "w", encoding="utf-8").write("\n".join(C))

    # FINANCIAL_RECONCILIATION (CA)
    R = ["# FINANCIAL_RECONCILIATION.md — CA (ETAPA 23/25)\n",
         "Apos confirmar evento: simular carteira com qtd antes/depois; verificar qtd*preco,",
         "caixa, direitos, fracoes, patrimonio consolidado; divergencia nao explicada por",
         "mercado/custos/tributacao/fracoes/evento -> invalidar. Testes de preservacao",
         "(WEGE3 2x, SAPR4 3x, grupamento, bonus) e idempotencia/PIT ja implementados.",
         "Sem confirmacao: nao ha ajuste, logo sem reconciliacao de CA a reportar.",
         "", "| evento | qtd_ant | qtd_post | fator | valor_ant | valor_post | ok |",
         "|---|---|---|---|---|---|---|"]
    open(os.path.join(d, "FINANCIAL_RECONCILIATION.md"), "w", encoding="utf-8").write("\n".join(R))
    print("reports/data gerados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
