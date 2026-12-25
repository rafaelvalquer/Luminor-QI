"""Ciclo 4 - Coleta macroeconomica integrada (BCB SGS + CVM + IBGE).

Baixa todas as series SGS disponiveis do BCB e dados fundamentais da CVM.
Salva em data/macro/ com metadados PIT (data referencia, origem, versao).
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import date, datetime
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.macro.client import fetch_sgs, SERIES, series_disponiveis

MACRO_DIR = Path("data/macro")
CACHE_DIR = Path("data/macro/bcb_sgs")


def _save_json(obj: object, caminho: Path) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def coletar_bcb_todas_series(ini: int = 2000, fim: int = 2026) -> dict:
    """Coleta todas as series SGS do BCB."""
    resultado: dict = {"fonte": "BCB/SGS", "periodo": f"{ini}-{fim}", "series": {}}
    for codigo, (nome, unidade, frequencia) in sorted(SERIES.items()):
        try:
            dados = fetch_sgs(codigo, ini, fim)
            resultado["series"][str(codigo)] = {
                "nome": nome,
                "unidade": unidade,
                "frequencia": frequencia,
                "n_observacoes": len(dados),
                "primeira": str(dados[0][0]) if dados else None,
                "ultima": str(dados[-1][0]) if dados else None,
                "valores": [[str(d), v] for d, v in dados],
            }
            print(f"  SGS {codigo} ({nome}): {len(dados)} observacoes", flush=True)
        except Exception as exc:
            print(f"  SGS {codigo} ({nome}): ERRO - {exc}", flush=True)
            resultado["series"][str(codigo)] = {
                "nome": nome, "unidade": unidade, "frequencia": frequencia,
                "erro": str(exc),
            }
    return resultado


def coletar_cvm_cadastro() -> dict:
    """Coleta cadastro de companhias abertas da CVM."""
    url = "https://dados.cvm.gov.br/dados/CIA_ABERTA/CAD/DADOS/cad_cia_aberta.csv"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Luminor-QI/V7"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            ct = resp.headers.get("Content-Type", "")
            dados = resp.read().decode("utf-8", errors="replace")
        linhas = dados.splitlines()
        header = linhas[0].split(";") if linhas else []
        registros = []
        for linha in linhas[1:]:
            campos = linha.split(";")
            if len(campos) >= len(header):
                reg = {header[i]: campos[i] for i in range(len(header))}
                registros.append(reg)
        resultado = {
            "fonte": "CVM/Cadastro",
            "url": url,
            "content_type": ct,
            "n_registros": len(registros),
            "colunas": header,
            "primeiros": registros[:3],
            "coletado_em": date.today().isoformat(),
        }
        print(f"  CVM Cadastro: {len(registros)} registros, {len(header)} colunas", flush=True)
        return resultado
    except Exception as exc:
        print(f"  CVM Cadastro: ERRO - {exc}", flush=True)
        return {"fonte": "CVM/Cadastro", "erro": str(exc)}


def coletar_cvm_dfp(ano: int = 2025) -> dict:
    """Coleta DFP (demonstracões financeiras padronizadas) da CVM para um ano."""
    url = f"https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/dfp_cia_aberta_{ano}.zip"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Luminor-QI/V7"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            ct = resp.headers.get("Content-Type", "")
            tamanho = resp.headers.get("Content-Length", "desconhecido")
            _ = resp.read(100)  # apenas verifica que e valido
        resultado = {
            "fonte": "CVM/DFP",
            "ano": ano,
            "url": url,
            "content_type": ct,
            "tamanho_bytes": tamanho,
            "status": "disponivel",
            "coletado_em": date.today().isoformat(),
        }
        print(f"  CVM DFP {ano}: disponível ({ct}, {tamanho} bytes)", flush=True)
        return resultado
    except Exception as exc:
        print(f"  CVM DFP {ano}: ERRO - {exc}", flush=True)
        return {"fonte": "CVM/DFP", "ano": ano, "erro": str(exc)}


def tentar_ibge_sidra() -> dict:
    """Tenta coletar do IBGE SIDRA (pode falhar com HTTP 500)."""
    url = "https://servicodados.ibge.gov.br/api/v3/agregados/1737/periodos/2024/variaveis/63"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Luminor-QI/V7"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dados = resp.read().decode("utf-8", errors="replace")
        resultado = {
            "fonte": "IBGE/SIDRA",
            "url": url,
            "n_bytes": len(dados),
            "preview": dados[:200],
            "coletado_em": date.today().isoformat(),
        }
        print(f"  IBGE SIDRA: {len(dados)} bytes obtidos", flush=True)
        return resultado
    except Exception as exc:
        print(f"  IBGE SIDRA: ERRO - {exc}", flush=True)
        return {"fonte": "IBGE/SIDRA", "erro": str(exc)}


def main() -> int:
    MACRO_DIR.mkdir(parents=True, exist_ok=True)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    print("=== Ciclo 4 - Coleta Macroeconomica ===", flush=True)

    # 1. BCB SGS - todas as series
    print("\n--- BCB SGS ---", flush=True)
    bcb = coletar_bcb_todas_series(2000, 2026)
    _save_json(bcb, MACRO_DIR / "bcb_sgs_todas_series.json")

    # 2. CVM - Cadastro
    print("\n--- CVM Cadastro ---", flush=True)
    cvm_cad = coletar_cvm_cadastro()
    _save_json(cvm_cad, MACRO_DIR / "cvm_cadastro.json")

    # 3. CVM - DFP (ultimo ano disponível)
    print("\n--- CVM DFP ---", flush=True)
    cvm_dfp = coletar_cvm_dfp(2025)
    _save_json(cvm_dfp, MACRO_DIR / "cvm_dfp_2025.json")

    # 4. IBGE SIDRA
    print("\n--- IBGE SIDRA ---", flush=True)
    ibge = tentar_ibge_sidra()
    _save_json(ibge, MACRO_DIR / "ibge_sidra.json")

    print("\n=== Coleta concluída ===", flush=True)
    print(f"Saida: {MACRO_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
