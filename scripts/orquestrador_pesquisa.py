"""Orquestrador de pesquisa quantitativa persistente (P5).

Executa o ciclo GERAR -> TESTAR -> OTIMIZAR -> VALIDAR -> CLASSIFICAR ->
REGISTRAR -> EVOLUIR, salvando checkpoint apos cada estagio para retomada
(idempotente). Nenhum dado futuro influencia a escolha de parametros.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, cast

ESTAGIOS: list[str] = [
    "GERAR",
    "TESTAR",
    "OTIMIZAR",
    "VALIDAR",
    "CLASSIFICAR",
    "REGISTRAR",
    "EVOLUIR",
]


@dataclass
class OrquestradorPesquisa:
    """Estado persistente do ciclo de pesquisa."""

    caminho_checkpoint: Path
    concluidos: list[str] = field(default_factory=list)
    resultados: dict[str, Any] = field(default_factory=dict)
    ultimo_estagio: str | None = None

    def __post_init__(self) -> None:
        """Carrega o checkpoint existente, se houver."""
        self.carregar_estado()

    # ------------------------------------------------------------------
    # Persistencia
    # ------------------------------------------------------------------
    def _carregar(self) -> dict[str, Any]:
        if not self.caminho_checkpoint.exists():
            return {}
        return cast(dict[str, Any], json.loads(self.caminho_checkpoint.read_text(encoding="utf-8")))

    def salvar(self) -> None:
        payload = {
            "concluidos": self.concluidos,
            "resultados": self.resultados,
            "ultimo_estagio": self.ultimo_estagio,
        }
        self.caminho_checkpoint.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def carregar_estado(self) -> None:
        estado = self._carregar()
        if estado:
            self.concluidos = list(estado.get("concluidos", []))
            self.resultados = dict(estado.get("resultados", {}))
            self.ultimo_estagio = estado.get("ultimo_estagio")

    # ------------------------------------------------------------------
    # Ciclo
    # ------------------------------------------------------------------
    def estagio_concluido(self, estagio: str) -> bool:
        return estagio in self.concluidos

    def executar_estagio(
        self,
        estagio: str,
        funcao: Callable[[dict[str, Any]], Any],
        **kwargs: Any,
    ) -> Any:
        """Executa um estagio (se ainda nao concluido) e persiste o checkpoint."""
        if self.estagio_concluido(estagio):
            return self.resultados.get(estagio)
        resultado = funcao(self.resultados, **kwargs)
        self.resultados[estagio] = resultado
        self.concluidos.append(estagio)
        self.ultimo_estagio = estagio
        self.salvar()
        return resultado

    def executar(self, funcoes: dict[str, Callable[[dict[str, Any]], Any]]) -> dict[str, Any]:
        """Executa todos os estagios na ordem, pulando os ja concluidos."""
        for estagio in ESTAGIOS:
            if estagio not in funcoes:
                continue
            self.executar_estagio(estagio, funcoes[estagio])
        return self.resultados


def novo_orquestrador(caminho: str | Path) -> OrquestradorPesquisa:
    """Cria (ou carrega) um orquestrador a partir do caminho do checkpoint."""
    return OrquestradorPesquisa(Path(caminho))
