"""Testes de coleta de eventos/economicos (sem sinteticos; falha sem fonte)."""

import json
from pathlib import Path

from integrations.corporate_events.coletor_eventos import coletar_eventos_de_arquivo
from integrations.economic_data.collectors import coletar_bcb_sgs, coletar_ibge_sidra


def test_coletor_eventos_csv_valido(tmp_path: Path):
    p = tmp_path / "eventos.csv"
    p.write_text(
        "ticker,tipo,data_ex,valor_por_acao,data_divulgacao,versao,id_evento\n"
        "PETR4,dividend,2025-01-10,1.50,2025-01-09,1,div1\n"
        "PETR4,split,2025-02-01,,2025-01-30,1,spl1\n",
        encoding="utf-8",
    )
    res = coletar_eventos_de_arquivo(p)
    assert res.estado == "IMPORTADO"
    assert len(res.eventos) == 2
    divs = [e for e in res.eventos if e.tipo == "dividend"]
    assert divs[0].valor_por_acao == 1.5
    splits = [e for e in res.eventos if e.tipo == "split"]
    assert splits[0].fator_ajuste == 1.0  # ausente -> 1


def test_coletor_eventos_json_com_aliases(tmp_path: Path):
    p = tmp_path / "eventos.json"
    p.write_text(json.dumps([
        {"ativo": "ITUB4", "tipo_evento": "jcp", "ex_date": "2025-03-10",
         "value": 0.80, "divulgacao": "2025-03-05", "version": 1, "id": "jcp1"},
    ]), encoding="utf-8")
    res = coletar_eventos_de_arquivo(p)
    assert res.estado == "IMPORTADO"
    assert len(res.eventos) == 1
    e = res.eventos[0]
    assert e.ticker == "ITUB4"
    assert e.tipo == "jcp"
    assert e.valor_por_acao == 0.8


def test_coletor_eventos_tipo_invalido_ignora(tmp_path: Path):
    p = tmp_path / "e.csv"
    p.write_text(
        "ticker,tipo,data_ex\nX,unknownevent,2025-01-01\nY,dividend,2025-01-02\n",
        encoding="utf-8",
    )
    res = coletar_eventos_de_arquivo(p)
    assert len(res.eventos) == 1
    assert res.eventos[0].tipo == "dividend"


def test_coletor_eventos_sem_arquivo_bloqueia(tmp_path: Path):
    res = coletar_eventos_de_arquivo(tmp_path / "nao_existe.csv")
    assert res.estado == "BLOQUEADO"
    assert res.erros


def test_bcb_sgs_csv(tmp_path: Path):
    p = tmp_path / "sgs.csv"
    p.write_text(
        "codigo,data,valor\n432,2025-01-02,0.50\n432,2025-01-03,0.52\n",
        encoding="utf-8",
    )
    res = coletar_bcb_sgs(p)
    assert res.estado == "IMPORTADO"
    assert len(res.registros) == 2
    assert res.registros[0]["valor"] == 0.5


def test_ibge_sidra_json(tmp_path: Path):
    p = tmp_path / "sidra.json"
    p.write_text(json.dumps([
        {"tabela": "5932", "periodo": "2024", "valor": 123.4, "variavel": "producao"},
    ]), encoding="utf-8")
    res = coletar_ibge_sidra(p)
    assert res.estado == "IMPORTADO"
    assert len(res.registros) == 1
    assert res.registros[0]["valor"] == 123.4


def test_economicos_sem_arquivo_bloqueia(tmp_path: Path):
    assert coletar_bcb_sgs(tmp_path / "x.csv").estado == "BLOQUEADO"
    assert coletar_ibge_sidra(tmp_path / "x.json").estado == "BLOQUEADO"
