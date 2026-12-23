"""Testes do orquestrador de pesquisa persistente (P5)."""

from scripts.orquestrador_pesquisa import ESTAGIOS, novo_orquestrador


def _conta(chamadas: list[str], estagio: str) -> None:
    chamadas.append(estagio)


def test_estagios_na_ordem_correta():
    assert ESTAGIOS == [
        "GERAR",
        "TESTAR",
        "OTIMIZAR",
        "VALIDAR",
        "CLASSIFICAR",
        "REGISTRAR",
        "EVOLUIR",
    ]


def test_executar_estagio_roda_e_persiste(tmp_path):
    orquestrador = novo_orquestrador(tmp_path / "ck.json")
    chamadas: list[str] = []

    def gerar(resultados, **kw):
        _conta(chamadas, "GERAR")
        return {"janela": (0, 100)}

    res = orquestrador.executar_estagio("GERAR", gerar)
    assert res == {"janela": (0, 100)}
    assert orquestrador.concluidos == ["GERAR"]
    assert orquestrador.ultimo_estagio == "GERAR"
    assert chamadas == ["GERAR"]

    # checkpoint no disco
    import json

    disco = json.loads((tmp_path / "ck.json").read_text(encoding="utf-8"))
    assert disco["concluidos"] == ["GERAR"]


def test_estagio_ja_concluido_nao_reexecuta(tmp_path):
    orquestrador = novo_orquestrador(tmp_path / "ck.json")
    chamadas: list[str] = []

    def funcao(resultados, **kw):
        _conta(chamadas, "TESTAR")
        return 42

    orquestrador.executar_estagio("TESTAR", funcao)
    orquestrador.executar_estagio("TESTAR", funcao)  # nao deve rodar de novo
    assert chamadas == ["TESTAR"]
    assert orquestrador.resultados["TESTAR"] == 42


def test_executar_respeita_ordem_e_retoma(tmp_path):
    caminho = tmp_path / "ck.json"
    orquestrador = novo_orquestrador(caminho)
    chamadas: list[str] = []

    def fez(resultados, estagio: str):
        _conta(chamadas, estagio)
        return estagio

    orquestrador.executar({"GERAR": lambda r: fez(r, "GERAR")})
    orquestrador.executar_estagio("TESTAR", lambda r: fez(r, "TESTAR"))
    assert chamadas == ["GERAR", "TESTAR"]

    # Retoma: estagios ja concluidos nao rodam de novo
    orquestrador2 = novo_orquestrador(caminho)
    chamadas2: list[str] = []
    orquestrador2.executar({"GERAR": lambda r: chamadas2.append("GERAR")})
    assert chamadas2 == []
    assert orquestrador2.concluidos == ["GERAR", "TESTAR"]
