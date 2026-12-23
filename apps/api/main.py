from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from apps.api.routes import router
from core.config import settings
from core.logging import setup_logging
from core.security.audit import get_audit_logger

setup_logging()

app = FastAPI(
    title="Luminor Quant Lab API",
    version=settings.app_version,
    description="API do Laboratório de Pesquisa Quantitativo — B3",
    debug=settings.app_debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept", "Origin"],
    expose_headers=["X-Audit-Event-Id"],
)

_audit = get_audit_logger()


@app.middleware("http")
async def audit_middleware(request: Request, call_next):
    """Middleware de auditoria: registra cada requisição com usuário, rota e resultado."""
    auth_header = request.headers.get("authorization", "")
    username: str | None = None
    user_id: str | None = None
    if auth_header.lower().startswith("bearer "):
        token = auth_header[len("bearer ") :]
        from core.security.auth import decode_token
        from core.security.models import TokenData

        token_data: TokenData | None = decode_token(token)
        if token_data is not None:
            username = token_data.username
            from core.security.auth import get_user_store

            user = get_user_store().get_by_username(username) if username else None
            if user is not None:
                user_id = user.id

    entry = _audit.log(
        action=f"{request.method} {request.url.path}",
        resource="http",
        user_id=user_id,
        username=username,
        details={"path": str(request.url.path), "method": request.method},
        outcome="success",
    )

    response = await call_next(request)

    # Marca falha se o status for erro
    if response.status_code >= 400:
        _audit.log(
            action=f"{request.method} {request.url.path}",
            resource="http",
            user_id=user_id,
            username=username,
            details={
                "path": str(request.url.path),
                "method": request.method,
                "status": response.status_code,
            },
            outcome="failure",
        )

    response.headers["X-Audit-Event-Id"] = entry.event_id
    return response


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": settings.app_name, "version": settings.app_version}


@app.get("/")
async def root() -> dict[str, Any]:
    return {
        "service": "Luminor Quant Lab API",
        "version": settings.app_version,
        "docs": "/docs",
        "health": "/health",
    }


app.include_router(router, prefix="/api")


__all__ = ["app"]
