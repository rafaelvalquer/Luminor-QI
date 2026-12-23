"""Modelos de segurança e governança (P18)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any


class UserRole(str, Enum):
    """Funções de usuário com controle de acesso baseado em papel (RBAC)."""

    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class TokenType(str, Enum):
    BEARER = "bearer"


class User:
    """Usuário do sistema com credenciais e função."""

    def __init__(
        self,
        id: str,
        username: str,
        email: str,
        hashed_password: str,
        role: UserRole = UserRole.VIEWER,
        is_active: bool = True,
        created_at: datetime | None = None,
        updated_at: datetime | None = None,
    ) -> None:
        """Cria um usuário com credenciais, função e status de ativo."""
        self.id = id
        self.username = username
        self.email = email
        self.hashed_password = hashed_password
        self.role = role
        self.is_active = is_active
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or self.created_at

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "role": self.role.value,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class Token:
    """Token de acesso JWT."""

    def __init__(self, access_token: str, token_type: TokenType = TokenType.BEARER) -> None:
        """Cria um token de acesso JWT."""
        self.access_token = access_token
        self.token_type = token_type

    def to_dict(self) -> dict[str, str]:
        return {"access_token": self.access_token, "token_type": self.token_type.value}


class TokenData:
    """Dados decodificados de um token JWT."""

    def __init__(self, username: str | None = None, roles: list[str] | None = None) -> None:
        """Cria os dados decodificados de um token JWT."""
        self.username = username
        self.roles = roles or []


__all__ = ["User", "UserRole", "Token", "TokenType", "TokenData"]
