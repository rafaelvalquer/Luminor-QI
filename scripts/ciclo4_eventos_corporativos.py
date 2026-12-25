"""Ciclo 4 - Registro e aplicação de eventos corporativos confirmados.

Registra os eventos documentados em core/corporate_actions/confirmed_events.py
no CorporateActionsEngine e executa o pipeline de ajuste de capital nos
dados Parquet dos ativos afetados (WEGE3, SAPR4, PSSA3).

Salva relatorio em data/reports/corporate_actions/.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pandas as pd

from core.corporate_actions.engine import CorporateActionsEngine
from core.corporate_actions.confirmed_events import eventos_confirmados
from core.corporate_actions.pipeline import (
    Evento as PipelineEvento,
    ajustar_capital,
    eventos_validos,
)
from core.market_data.historical_database import carregar_parquet

REPORT_DIR = Path("data/reports/corporate_events")
CURATED_DIR = Path("data/curated/b3/cotahist")


def _engine_evento(ev) -> dict:
    """Converte EventoCorporativo para dict do engine."""
    return {
        "ticker": ev.ticker_data,
        "tipo": ev.tipo.value,
        "data_evento": ev.data_ex.isoformat(),
        "valor": float(ev.fator),
        "fator": float(ev.fator),
        "data_declaracao": ev.data_com.isoformat() if ev.data_com else None,
        "data_divulgacao": None,
        "data_disponibilizacao": None,
        "origem": ev.fonte,
        "versao": 1,
    }


def _pipeline_evento(ev) -> PipelineEvento:
    """Converte EventoCorporativo para Evento do pipeline."""
    tipo_map = {
        "desdobramento": "desdobramento",
        "bonificacao": "bonificacao",
    }
    return PipelineEvento(
        tipo=tipo_map.get(ev.tipo.value, "outro"),
        data_ex=ev.data_ex,
        data_anuncio=ev.data_com,
        data_efetiva=ev.data_efetiva,
        fator_acoes=float(ev.fator) if ev.tipo.value == "desdobramento" else 1.0,
        fator_preco=1.0 / float(ev.fator) if ev.tipo.value == "desdobramento" else 1.0,
        provento_por_acao=0.0,
        fonte=ev.fonte,
        validado=True,
        em_quarentena=False,
        observacao=ev.observacao,
    )


def main() -> int:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    engine = CorporateActionsEngine()
    eventos = eventos_confirmados()
    print(f"Eventos confirmados: {len(eventos)}", flush=True)

    registros_engine = []
    registros_pipeline = []
    for ev in eventos:
        reg_engine = _engine_evento(ev)
        engine.registrar_evento(**reg_engine)
        registros_engine.append(reg_engine)

        reg_pipe = _pipeline_evento(ev)
        registros_pipeline.append(reg_pipe)
        print(f"  {ev.ticker_data} {ev.tipo.value} {ev.data_ex} fator={ev.fator} ({ev.fonte})", flush=True)

    # Listar eventos registrados
    listados = engine.listar_eventos()
    print(f"\nEventos no engine: {len(listados)}", flush=True)

    # Aplicar ajuste de capital nos Parquet dos ativos afetados
    ativos_afetados = sorted({ev.ticker_data for ev in eventos})
    print(f"\nAtivos afetados: {ativos_afetados}", flush=True)

    resultados_ajuste = []
    for ativo in ativos_afetados:
        pq_pattern = str(CURATED_DIR / f"ano=*" / "*.parquet")
        # Carregar todos os parquet do ativo (buscar em todos os anos)
        import duckdb
        con = duckdb.connect()
        try:
            df_all = con.execute(
                f"SELECT * FROM read_parquet('{pq_pattern}', hive_partitioning=true) WHERE codneg = '{ativo}' ORDER BY data_pregao"
            ).fetchdf()
        except Exception as exc:
            print(f"  {ativo}: ERRO ao carregar parquet: {exc}", flush=True)
            con.close()
            continue
        con.close()

        if df_all.empty:
            print(f"  {ativo}: sem dados no parquet", flush=True)
            continue

        print(f"  {ativo}: {len(df_all)} registros no parquet", flush=True)

        # Preparar precos e volumes para ajuste (colunas sao VARCHAR no Parquet)
        df_all["data_pregao"] = pd.to_datetime(df_all["data_pregao"])
        precos = pd.to_numeric(df_all.set_index("data_pregao")["preult"], errors="coerce") / 100.0
        volumes = pd.to_numeric(df_all.set_index("data_pregao")["quatot"], errors="coerce")

        # Eventos deste ativo (do confirmed_events)
        evs_ativo = []
        for ev in eventos_confirmados():
            if ev.ticker_data == ativo:
                evs_ativo.append(_pipeline_evento(ev))

        evs_validos = eventos_validos(evs_ativo)
        print(f"  {ativo}: {len(evs_validos)} eventos validos para ajuste", flush=True)

        if not evs_validos:
            continue

        precos_aj, volumes_aj, registros = ajustar_capital(precos, volumes, evs_validos)

        # Verificar preservacao de patrimonio (preco * quantidade)
        patrimonio_orig = (precos * volumes).sum()
        if volumes_aj is not None:
            patrimonio_aj = (precos_aj * volumes_aj).sum()
        else:
            patrimonio_aj = (precos_aj * volumes).sum()
        diff_pct = abs(patrimonio_aj - patrimonio_orig) / patrimonio_orig * 100 if patrimonio_orig > 0 else 0

        resultados_ajuste.append({
            "ativo": ativo,
            "n_registros_orig": len(precos),
            "n_eventos_aplicados": len(evs_validos),
            "patrimonio_original": float(patrimonio_orig),
            "patrimonio_ajustado": float(patrimonio_aj),
            "diff_pct": float(diff_pct),
            "eventos": [{"tipo": e.tipo, "data_ex": str(e.data_ex), "fator_acoes": e.fator_acoes, "fator_preco": e.fator_preco} for e in evs_validos],
        })
        print(f"  {ativo}: patrimonio orig={patrimonio_orig:.2f} aj={patrimonio_aj:.2f} diff={diff_pct:.4f}%", flush=True)

    # Salvar relatorio
    relatorio = {
        "coletado_em": datetime.now().isoformat(),
        "eventos_registrados": registros_engine,
        "n_eventos": len(registros_engine),
        "ativos_afetados": ativos_afetados,
        "resultados_ajuste": resultados_ajuste,
    }
    caminho = REPORT_DIR / "eventos_corporativos_confirmados.json"
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2, default=str)
    print(f"\nRelatorio salvo: {caminho}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
