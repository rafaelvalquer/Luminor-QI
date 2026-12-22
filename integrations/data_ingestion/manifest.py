"""Manifest e rastreabilidade para importações de dados.

Registra origem, período, arquivo, hash SHA-256, contagem de registros
e status da importação. Nunca contém dados financeiros reais.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass
class ManifestoImportacao:
    """Metadados reproduzíveis de uma importação."""

    fonte: str
    ativo: str
    periodo_inicio: str
    periodo_fim: str
    arquivo: str
    sha256: str
    registros: int
    status: str = "pendente"
    criado_em: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    observacoes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ManifestoImportacao":
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


def calcular_sha256(caminho: Path) -> str:
    """Calcula SHA-256 de um arquivo."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def salvar_manifesto(manifesto: ManifestoImportacao, destino: Path) -> None:
    """Grava o manifesto em JSON."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(
        json.dumps(manifesto.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def carregar_manifesto(caminho: Path) -> ManifestoImportacao:
    """Carrega um manifesto JSON."""
    return ManifestoImportacao.from_dict(json.loads(caminho.read_text(encoding="utf-8")))


__all__ = ["ManifestoImportacao", "calcular_sha256", "salvar_manifesto", "carregar_manifesto"]
