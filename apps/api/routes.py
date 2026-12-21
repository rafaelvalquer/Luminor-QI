"""API routes (placeholder)."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/status")
async def status() -> dict[str, str]:
    return {"status": "operational"}
