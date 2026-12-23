"""Autenticação e autorização (P18).

Fornece hash de senha (bcrypt via passlib), geração/verificação de JWT
e autenticação de usuários. O armazenamento de usuários é em memória
(compatível com testes), inicializado com um usuário admin default.
"""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from typing import Any, cast

from jose import JWTError, jwt
from passlib.context import CryptContext

from core.config import settings
from core.security.models import Token, TokenData, User, UserRole

# Contexto de hash de senha (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"

# Usuário admin default (somente desenvolvimento; em produção deve vir do banco)
_DEFAULT_ADMIN = User(
    id="USR_0001",
    username="admin",
    email="admin@luminor.local",
    hashed_password="",  # preenchido em _init_default_users
    role=UserRole.ADMIN,
    is_active=True,
)


class UserStore:
    """Armazena usuários em memória com segurança de concorrência."""

    def __init__(self) -> None:
        """Inicializa o armazenamento de usuários em memória."""
        self._users: dict[str, User] = {}
        self._by_username: dict[str, str] = {}
        self._lock = threading.RLock()
        self._contador = 0

    def _novo_id(self) -> str:
        self._contador += 1
        return f"USR_{self._contador:04d}"

    def _init_default_users(self) -> None:
        admin = _DEFAULT_ADMIN
        admin.hashed_password = pwd_context.hash("admin123")
        self._users[admin.id] = admin
        self._by_username[admin.username] = admin.id
        # O admin ocupa USR_0001; o próximo ID gerado deve ser USR_0002.
        self._contador = 1

    def add(self, user: User) -> None:
        with self._lock:
            if not user.id:
                user.id = self._novo_id()
            self._users[user.id] = user
            self._by_username[user.username] = user.id

    def get_by_id(self, user_id: str) -> User | None:
        with self._lock:
            return self._users.get(user_id)

    def get_by_username(self, username: str) -> User | None:
        with self._lock:
            user_id = self._by_username.get(username)
            if user_id is None:
                return None
            return self._users.get(user_id)

    def list_all(self) -> list[User]:
        with self._lock:
            return list(self._users.values())


_user_store = UserStore()
_user_store._init_default_users()


def get_user_store() -> UserStore:
    """Retorna o armazenamento de usuários (singleton)."""
    return _user_store


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha em texto plano corresponde ao hash."""
    return cast(bool, pwd_context.verify(plain_password, hashed_password))


def get_password_hash(password: str) -> str:
    """Gera o hash bcrypt de uma senha."""
    return cast(str, pwd_context.hash(password))


def authenticate_user(username: str, password: str) -> User | None:
    """Autentica um usuário por username e senha.

    Retorna o usuário se as credenciais estiverem corretas e ativas,
    caso contrário retorna None.
    """
    user = _user_store.get_by_username(username)
    if user is None:
        return None
    if not user.is_active:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    return user


def create_access_token(
    data: dict[str, Any],
    expires_delta: timedelta | None = None,
) -> str:
    """Cria um JWT de acesso assinado com a chave secreta da aplicação."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({"exp": expire})
    encoded_jwt = cast(
        str, jwt.encode(to_encode, settings.secret_key, algorithm=ALGORITHM)
    )
    return encoded_jwt


def create_token_for_user(user: User) -> Token:
    """Cria um token de acesso para o usuário informado."""
    access_token = create_access_token(
        data={
            "sub": user.username,
            "user_id": user.id,
            "role": user.role.value,
        }
    )
    return Token(access_token=access_token)


def decode_token(token: str) -> TokenData | None:
    """Decodifica e valida um JWT, retornando os dados do token ou None."""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        username: str | None = payload.get("sub")
        roles_raw = payload.get("role")
        roles: list[str] = [roles_raw] if isinstance(roles_raw, str) else []
        if username is None:
            return None
        return TokenData(username=username, roles=roles)
    except JWTError:
        return None


__all__ = [
    "UserStore",
    "get_user_store",
    "verify_password",
    "get_password_hash",
    "authenticate_user",
    "create_access_token",
    "create_token_for_user",
    "decode_token",
    "ALGORITHM",
]
