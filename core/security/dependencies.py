"""Dependências de autenticação e autorização para FastAPI (P18)."""

from __future__ import annotations

from typing import Annotated, Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer

from core.security.auth import decode_token, get_user_store
from core.security.models import User, UserRole

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
) -> User:
    """Retorna o usuário autenticado a partir do token Bearer.

    Levanta HTTP 401 quando o token é inválido ou o usuário não existe
    ou está inativo.
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token_data = decode_token(token)
    if token_data is None or token_data.username is None:
        raise credentials_exception
    user = get_user_store().get_by_username(token_data.username)
    if user is None or not user.is_active:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Retorna o usuário atual apenas se estiver ativo."""
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Usuário inativo")
    return current_user


def require_role(*allowed_roles: UserRole) -> Callable[[User], User]:
    """Exige que o usuario possua uma das funcoes informadas.

    Exemplo: ``Depends(require_role(UserRole.ADMIN, UserRole.ANALYST))``
    """

    def role_checker(
        current_user: Annotated[User, Depends(get_current_active_user)],
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permissão insuficiente para este recurso",
            )
        return current_user

    return role_checker


# Dependências prontas para uso nas rotas (Depends dentro do Annotated;
# usar apenas a anotação de tipo nos parâmetros, sem = Depends(...)).
CurrentUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_role(UserRole.ADMIN))]
AnalystUser = Annotated[User, Depends(require_role(UserRole.ADMIN, UserRole.ANALYST))]
ViewerUser = Annotated[
    User, Depends(require_role(UserRole.ADMIN, UserRole.ANALYST, UserRole.VIEWER))
]


def is_authenticated(request: Request) -> bool:
    """Verifica se a requisição possui um token válido (para middleware)."""
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return False
    token = auth[len("bearer ") :]
    return decode_token(token) is not None


__all__ = [
    "oauth2_scheme",
    "get_current_user",
    "get_current_active_user",
    "require_role",
    "CurrentUser",
    "AdminUser",
    "AnalystUser",
    "ViewerUser",
    "is_authenticated",
]
