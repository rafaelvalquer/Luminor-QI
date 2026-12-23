"""Módulo de Segurança e Governança (P18).

Fornece autenticação JWT, autorização baseada em papel (RBAC) e
auditoria de eventos para o Luminor Quant Lab.
"""

from core.security.audit import AuditEntry, AuditLogger, get_audit_logger
from core.security.auth import (
    ALGORITHM,
    UserStore,
    authenticate_user,
    create_access_token,
    create_token_for_user,
    decode_token,
    get_password_hash,
    get_user_store,
    verify_password,
)
from core.security.dependencies import (
    AdminUser,
    AnalystUser,
    CurrentUser,
    ViewerUser,
    get_current_active_user,
    get_current_user,
    is_authenticated,
    oauth2_scheme,
    require_role,
)
from core.security.models import Token, TokenData, TokenType, User, UserRole

__all__ = [
    "User",
    "UserRole",
    "Token",
    "TokenType",
    "TokenData",
    "verify_password",
    "get_password_hash",
    "authenticate_user",
    "create_access_token",
    "create_token_for_user",
    "decode_token",
    "get_user_store",
    "UserStore",
    "get_current_user",
    "get_current_active_user",
    "require_role",
    "CurrentUser",
    "AdminUser",
    "AnalystUser",
    "ViewerUser",
    "oauth2_scheme",
    "is_authenticated",
    "AuditLogger",
    "AuditEntry",
    "get_audit_logger",
    "ALGORITHM",
]
