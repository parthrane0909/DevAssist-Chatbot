"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.schemas.upload import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse, tags=["health"])
async def health() -> HealthResponse:
    """Liveness probe — exposes no configuration or credentials."""
    return HealthResponse(status="ok")
