"""Importador de dados CVM DFP/ITR para formato estruturado com ponto no tempo."""
from __future__ import annotations

import csv
import io
import json
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Contas-chave do DRE (Demonstração do Resultado)
CONTAS_DRE = {
    "3.01": "receita_liquida",
    "3.02": "custo_vendas",
    "3.03": "lucro_bruto",
    "3.04": "despesas_operacionais",
    "3.05": "ebit",
    "3.06": "resultado_financeiro",
    "3.07": "lucro_antes_ir",
    "3.08": "ir_csll",
    "3.09": "lucro_liquido",
    "3.10": "lucro_liquido_atribuivel",
}

# Contas-chave do BPA (Balance Sheet - Ativo)
CONTAS_BPA = {
    "1": "ativo_total",
    "1.01": "ativo_circulante",
    "1.02": "ativo_nao_circulante",
    "1.02.01": "ativo_realizavel_longo_prazo",
    "1.02.02": "investimentos",
    "1.02.03": "imobilizado",
    "1.02.04": "intangivel",
}

# Contas-chave do BPP (Balance Sheet - Passivo)
CONTAS_BPP = {
    "2": "passivo_total",
    "2.01": "passivo_circulante",
    "2.02": "passivo_nao_circulante",
    "2.03": "patrimonio_liquido",
    "2.03.01": "capital_social",
    "2.03.02": "reservas_lucros",
}


def _ler_csv_zip(zip_path: Path, nome_arquivo: str) -> list[dict[str, str]]:
    """Lê um CSV de dentro do zip."""
    with zipfile.ZipFile(zip_path) as z:
        with z.open(nome_arquivo) as f:
            reader = csv.DictReader(io.TextIOWrapper(f, encoding="latin-1"), delimiter=";")
            return list(reader)


def _parse_valor(valor: str) -> float:
    """Converte valor numérico do CVM (vírgula decimal, pontos de milhar)."""
    if not valor or valor == "0":
        return 0.0
    try:
        # Remoer pontos de milhar e converter vírgula para ponto
        v = valor.replace(".", "").replace(",", ".")
        return float(v)
    except (ValueError, TypeError):
        return 0.0


def _extrair_metricas(
    dre_rows: list[dict[str, str]],
    bpa_rows: list[dict[str, str]],
    bpp_rows: list[dict[str, str]],
    empresas_alvo: set[str] | None,
) -> dict[str, dict[str, Any]]:
    """Extrai métricas por empresa e período."""
    empresas = set()
    for r in dre_rows:
        if empresas_alvo is None or r.get("DENOM_CIA", "").upper() in empresas_alvo:
            empresas.add(r.get("DENOM_CIA", ""))

    dados = {}
    for emp in empresas:
        emp_dre = [r for r in dre_rows if r.get("DENOM_CIA") == emp]
        emp_bpa = [r for r in bpa_rows if r.get("DENOM_CIA") == emp]
        emp_bpp = [r for r in bpp_rows if r.get("DENOM_CIA") == emp]

        # Agrupar por data de referência
        periodos: dict[str, dict[str, float]] = {}
        for r in emp_dre:
            if r.get("ORDEM_EXERC") == "ÚLTIMO":
                dt_ref = r.get("DT_REFER", "")
                if not dt_ref:
                    continue
                if empresas_alvo is None or emp.upper() in empresas_alvo:
                    conta = r.get("CD_CONTA", "")
                    if conta in CONTAS_DRE:
                        periodos.setdefault(dt_ref, {})[CONTAS_DRE[conta]] = _parse_valor(r.get("VL_CONTA", "0"))

        for r in emp_bpa:
            if r.get("ORDEM_EXERC") == "ÚLTIMO":
                dt_ref = r.get("DT_REFER", "")
                if dt_ref:
                    if empresas_alvo is None or emp.upper() in empresas_alvo:
                        conta = r.get("CD_CONTA", "")
                        if conta in CONTAS_BPA:
                            periodos.setdefault(dt_ref, {})[CONTAS_BPA[conta]] = _parse_valor(r.get("VL_CONTA", "0"))

        for r in emp_bpp:
            if r.get("ORDEM_EXERC") == "ÚLTIMO":
                dt_ref = r.get("DT_REFER", "")
                if dt_ref:
                    if empresas_alvo is None or emp.upper() in empresas_alvo:
                        conta = r.get("CD_CONTA", "")
                        if conta in CONTAS_BPP:
                            periodos.setdefault(dt_ref, {})[CONTAS_BPP[conta]] = _parse_valor(r.get("VL_CONTA", "0"))

        # Calcular métricas derivadas por período
        for dt_ref, vals in periodos.items():
            rl = vals.get("receita_liquida", 0)
            ll = vals.get("lucro_liquido", 0)
            pl = vals.get("patrimonio_liquido", 0)
            at = vals.get("ativo_total", 0)
            pc = vals.get("passivo_circulante", 0)
            pn = vals.get("passivo_nao_circulante", 0)
            ebit = vals.get("ebit", 0)

            metricas = {
                "empresa": emp,
                "dt_referencia": dt_ref,
                "receita_liquida": rl,
                "lucro_liquido": ll,
                "patrimonio_liquido": pl,
                "ativo_total": at,
                "passivo_circulante": pc,
                "passivo_nao_circulante": pn,
                "ebit": ebit,
            }

            # Métricas derivadas
            if pl and pl != 0:
                metricas["roe"] = ll / pl
            if at and at != 0:
                metricas["roa"] = ll / at
            if rl and rl != 0:
                metricas["margem_liquida"] = ll / rl
            if ebit and at and at != 0:
                metricas["ebit_ativo"] = ebit / at

            dados.setdefault(emp, []).append(metricas)

    # Ordenar por data
    for emp in dados:
        dados[emp].sort(key=lambda x: x.get("dt_referencia", ""))

    return dados


def importar_cvm_ano(
    ano: int,
    zip_path: Path,
    tipo: str = "DFP",
    empresas_alvo: set[str] | None = None,
    salvar: bool = True,
) -> dict[str, Any]:
    """Importa DFP/ITR de um ano, extraindo métricas financeiras por empresa/período."""
    resultado: dict[str, Any] = {
        "ano": ano,
        "tipo": tipo,
        "estado": "ERRO",
        "n_empresas": 0,
        "n_registros": 0,
        "empresas": {},
        "erros": [],
    }

    try:
        # DRE consolidado
        dre_nome = f"{tipo.lower()}_cia_aberta_DRE_con_{ano}.csv"
        bpa_nome = f"{tipo.lower()}_cia_aberta_BPA_con_{ano}.csv"
        bpp_nome = f"{tipo.lower()}_cia_aberta_BPP_con_{ano}.csv"

        dre_rows = _ler_csv_zip(zip_path, dre_nome)
        bpa_rows = _ler_csv_zip(zip_path, bpa_nome)
        bpp_rows = _ler_csv_zip(zip_path, bpp_nome)

        resultado["n_registros"] = len(dre_rows) + len(bpa_rows) + len(bpp_rows)

        # Extrair métricas
        dados = _extrair_metricas(dre_rows, bpa_rows, bpp_rows, empresas_alvo)

        resultado["empresas"] = dados
        resultado["n_empresas"] = len(dados)
        resultado["estado"] = "IMPORTADO"

        if salvar:
            out_dir = Path("storage/processed/cvm")
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / f"{tipo.lower()}_{ano}.json"
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(dados, f, indent=2, default=str, ensure_ascii=False)

    except Exception as exc:
        resultado["erros"].append(str(exc))
        resultado["estado"] = "ERRO"

    return resultado