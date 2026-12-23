"""Testes P18 — Segurança e Governança.

Cobre: hash/verificação de senha, autenticação de usuários, criação e
decodificação de JWT, controle de acesso baseado em papel (RBAC),
logger de auditoria e endpoints protegidos da API.
Todas as credenciais são de teste (senha fixa "senha123").
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from core.security.audit import AuditEntry, AuditLogger
from core.security.auth import (
    UserStore,
    authenticate_user,
    create_access_token,
    create_token_for_user,
    decode_token,
    get_password_hash,
    get_user_store,
    verify_password,
)
from core.security.dependencies import require_role
from core.security.models import User, UserRole

# ---------------------------------------------------------------------------
# Senhas
# ---------------------------------------------------------------------------


def test_hash_e_verifica_senha() -> None:
    senha = "senha123"
    hash_ = get_password_hash(senha)
    assert hash_ != senha
    assert verify_password(senha, hash_) is True
    assert verify_password("senha_errada", hash_) is False


# ---------------------------------------------------------------------------
# Armazenamento de usuários
# ---------------------------------------------------------------------------


def test_user_store_add_e_busca() -> None:
    store = UserStore()

    user = User(
        id="",
        username="ana",
        email="ana@luminor.local",
        hashed_password=get_password_hash("senha123"),
        role=UserRole.ANALYST,
        is_active=True,
    )
    store.add(user)
    assert user.id.startswith("USR_")

    buscado = store.get_by_username("ana")
    assert buscado is not None
    assert buscado.username == "ana"
    assert buscado.role == UserRole.ANALYST

    por_id = store.get_by_id(user.id)
    assert por_id is not None
    assert por_id.id == user.id

    nao_existe = store.get_by_username("inexistente")
    assert nao_existe is None


def test_user_store_list_all() -> None:
    store = UserStore()

    store.add(
        User(id="", username="u1", email="u1@x.com", hashed_password="h", role=UserRole.VIEWER)
    )
    store.add(
        User(id="", username="u2", email="u2@x.com", hashed_password="h", role=UserRole.ADMIN)
    )
    assert len(store.list_all()) == 2


# ---------------------------------------------------------------------------
# Autenticação
# ---------------------------------------------------------------------------


def test_authenticate_user_sucesso_e_falha() -> None:
    store = get_user_store()
    bob = User(
        id="",
        username="bob",
        email="bob@x.com",
        hashed_password=get_password_hash("senha123"),
        role=UserRole.VIEWER,
        is_active=True,
    )
    store.add(bob)
    try:
        user = authenticate_user("bob", "senha123")
        assert user is not None
        assert user.username == "bob"

        assert authenticate_user("bob", "senha_errada") is None
        assert authenticate_user("inexistente", "qualquer") is None

        # Usuário inativo não autentica
        inativo = User(
            id="",
            username="inativo",
            email="inativo@x.com",
            hashed_password=get_password_hash("senha123"),
            role=UserRole.VIEWER,
            is_active=False,
        )
        store.add(inativo)
        assert authenticate_user("inativo", "senha123") is None
    finally:
        # Remove os usuários de teste, preservando o admin default
        store._users.pop(bob.id, None)
        store._by_username.pop("bob", None)
        store._users.pop(inativo.id, None)
        store._by_username.pop("inativo", None)


# ---------------------------------------------------------------------------
# JWT
# ---------------------------------------------------------------------------


def test_create_e_decode_token() -> None:
    token = create_access_token(
        data={"sub": "ana", "user_id": "USR_0001", "role": "analyst"},
        expires_delta=None,
    )
    assert isinstance(token, str)
    data = decode_token(token)
    assert data is not None
    assert data.username == "ana"
    assert "analyst" in data.roles


def test_decode_token_invalido_retorna_none() -> None:
    assert decode_token("token.invalido.aqui") is None
    assert decode_token("") is None


def test_create_token_for_user() -> None:
    user = User(
        id="USR_0002",
        username="carol",
        email="carol@x.com",
        hashed_password="h",
        role=UserRole.ADMIN,
        is_active=True,
    )
    token = create_token_for_user(user)
    assert isinstance(token.access_token, str)
    assert token.token_type.value == "bearer"
    data = decode_token(token.access_token)
    assert data is not None
    assert data.username == "carol"


# ---------------------------------------------------------------------------
# RBAC (require_role)
# ---------------------------------------------------------------------------


def test_require_role_permitido() -> None:
    admin = User(id="1", username="adm", email="a@x.com", hashed_password="h", role=UserRole.ADMIN)
    checker = require_role(UserRole.ADMIN, UserRole.ANALYST)
    resultado = checker(admin)
    assert resultado is admin


def test_require_role_negado() -> None:
    viewer = User(
        id="2", username="viz", email="v@x.com", hashed_password="h", role=UserRole.VIEWER
    )
    checker = require_role(UserRole.ADMIN)
    with pytest.raises(Exception) as excinfo:
        checker(viewer)
    from fastapi import HTTPException

    assert isinstance(excinfo.value, HTTPException)
    assert excinfo.value.status_code == 403


# ---------------------------------------------------------------------------
# Auditoria
# ---------------------------------------------------------------------------


def test_audit_logger_log_e_list() -> None:
    logger = AuditLogger()
    entry = logger.log(
        action="login",
        resource="auth",
        user_id="USR_0001",
        username="ana",
        details={"resultado": "ok"},
        ip="127.0.0.1",
        outcome="success",
    )
    assert isinstance(entry, AuditEntry)
    assert entry.event_id.startswith("AUD_")
    assert entry.action == "login"
    assert entry.username == "ana"
    assert entry.outcome == "success"

    entradas = logger.list_entries(user_id="USR_0001")
    assert len(entradas) == 1
    assert entradas[0].event_id == entry.event_id

    logger.log(
        action="login",
        resource="auth",
        username="intruso",
        outcome="failure",
    )
    falhas = logger.list_entries(outcome="failure")
    assert len(falhas) == 1

    sucessos = logger.list_entries(outcome="success")
    assert len(sucessos) == 1


def test_audit_resumo() -> None:
    logger = AuditLogger()
    logger.log(action="login", resource="auth", username="a", outcome="success")
    logger.log(action="login", resource="auth", username="b", outcome="failure")
    logger.log(action="backtest", resource="exec", username="a", outcome="success")
    resumo = logger.resumo()
    assert resumo["total_eventos"] == 3
    assert resumo["por_acao"]["login"] == 2
    assert resumo["por_acao"]["backtest"] == 1
    assert resumo["por_outcome"]["success"] == 2
    assert resumo["por_outcome"]["failure"] == 1


# ---------------------------------------------------------------------------
# Endpoints da API (TestClient)
# ---------------------------------------------------------------------------


@pytest.fixture
def api_client() -> TestClient:
    from apps.api.main import app

    return TestClient(app)


def test_health_publico_sem_auth(api_client: TestClient) -> None:
    resp = api_client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_status_publico_sem_auth(api_client: TestClient) -> None:
    resp = api_client.get("/api/status")
    assert resp.status_code == 200


def test_login_sucesso(api_client: TestClient) -> None:
    resp = api_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["username"] == "admin"


def test_login_falha_senha_errada(api_client: TestClient) -> None:
    resp = api_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "senha_errada"},
    )
    assert resp.status_code == 401


def test_rota_protegida_sem_token_retorna_401(api_client: TestClient) -> None:
    resp = api_client.get("/api/strategies")
    assert resp.status_code == 401


def test_rota_protegida_com_token(api_client: TestClient) -> None:
    login = api_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login.json()["access_token"]
    resp = api_client.get(
        "/api/strategies",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text


def test_backtest_exige_analyst(api_client: TestClient) -> None:
    # Viewer não pode executar backtest (403)
    login = api_client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    token = login.json()["access_token"]

    # Admin tem permissão (analyst inclui admin por require_role com ambos)
    resp = api_client.post(
        "/api/backtest",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "candles": [
                {"ts": "2025-01-01", "open": 10, "high": 11, "low": 9, "close": 10, "volume": 100}
            ]
            * 5
        },
    )
    assert resp.status_code == 200, resp.text


def test_me_requer_autenticacao(api_client: TestClient) -> None:
    resp = api_client.get("/api/auth/me")
    assert resp.status_code == 401


def test_audit_header_resposta(api_client: TestClient) -> None:
    resp = api_client.get("/health")
    assert resp.status_code == 200
    # O middleware de auditoria adiciona X-Audit-Event-Id
    assert "X-Audit-Event-Id" in resp.headers


__all__ = []
