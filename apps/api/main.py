from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from apps.api.routes import router
from core.config import settings
from core.logging import setup_logging

setup_logging()

app = FastAPI(
    title="Luminor Quant Lab API",
    version=settings.app_version,
    description="API do Laboratório de Pesquisa Quantitativo — B3",
    debug=settings.app_debug,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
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
