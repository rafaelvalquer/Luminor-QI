"""Auditoria de eventos de segurança (P18).

Registra eventos de autenticação, autorização e alterações de estado
em um arquivo JSONL e mantém uma cópia em memória para consultas.
Toda entrada carrega timestamp UTC, usuário, ação, recurso e metadados.
"""

from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from core.config import settings


@dataclass
class AuditEntry:
    """Uma entrada de auditoria."""

    event_id: str
    timestamp_utc: str
    user_id: str | None
    username: str | None
    action: str
    resource: str
    details: dict[str, Any] = field(default_factory=dict)
    ip: str | None = None
    outcome: str = "success"  # success | failure | error


class AuditLogger:
    """Logger de auditoria com persistência em JSONL e cache em memória."""

    def __init__(self, log_path: str | None = None) -> None:
        """Inicializa o logger de auditoria com caminho opcional para JSONL."""
        self._entries: list[AuditEntry] = []
        self._lock = threading.RLock()
        self._contador = 0
        self._log_path: Path | None = None
        if log_path is not None:
            self._log_path = Path(log_path)
            self._log_path.parent.mkdir(parents=True, exist_ok=True)

    def _novo_id(self) -> str:
        self._contador += 1
        return f"AUD_{self._contador:06d}"

    def _persist(self, entry: AuditEntry) -> None:
        if self._log_path is None:
            return
        linha = json.dumps(asdict(entry), default=str, ensure_ascii=False)
        with self._log_path.open("a", encoding="utf-8") as f:
            f.write(linha + "\n")

    def log(
        self,
        action: str,
        resource: str,
        *,
        user_id: str | None = None,
        username: str | None = None,
        details: dict[str, Any] | None = None,
        ip: str | None = None,
        outcome: str = "success",
    ) -> AuditEntry:
        """Registra um evento de auditoria."""
        entry = AuditEntry(
            event_id=self._novo_id(),
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            user_id=user_id,
            username=username,
            action=action,
            resource=resource,
            details=details or {},
            ip=ip,
            outcome=outcome,
        )
        with self._lock:
            self._entries.append(entry)
        self._persist(entry)
        return entry

    def list_entries(
        self,
        *,
        user_id: str | None = None,
        action: str | None = None,
        outcome: str | None = None,
        limit: int = 100,
    ) -> list[AuditEntry]:
        """Retorna entradas filtradas, mais recentes primeiro."""
        with self._lock:
            filtradas = list(self._entries)
        if user_id is not None:
            filtradas = [e for e in filtradas if e.user_id == user_id]
        if action is not None:
            filtradas = [e for e in filtradas if e.action == action]
        if outcome is not None:
            filtradas = [e for e in filtradas if e.outcome == outcome]
        filtradas.sort(key=lambda e: e.timestamp_utc, reverse=True)
        return filtradas[:limit]

    def resumo(self) -> dict[str, Any]:
        with self._lock:
            total = len(self._entries)
            por_acao: dict[str, int] = {}
            por_outcome: dict[str, int] = {}
            for e in self._entries:
                por_acao[e.action] = por_acao.get(e.action, 0) + 1
                por_outcome[e.outcome] = por_outcome.get(e.outcome, 0) + 1
        return {
            "total_eventos": total,
            "por_acao": por_acao,
            "por_outcome": por_outcome,
        }


_audit_logger = AuditLogger(log_path=settings.audit_log_path)


def get_audit_logger() -> AuditLogger:
    """Retorna o logger de auditoria (singleton)."""
    return _audit_logger


__all__ = ["AuditEntry", "AuditLogger", "get_audit_logger"]
