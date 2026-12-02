"""System health and service metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.database import check_database_health

router = APIRouter(tags=["System"])


@router.get("/")
def root() -> dict:
    """Service overview endpoint."""
    settings = get_settings()
    return {
        "service": "CareerPath AI API",
        "status": "running",
        "environment": settings.environment,
        "docs": "/docs" if not settings.is_production else None,
    }


@router.get("/health")
def health() -> dict:
    """Health check verifying Neon PostgreSQL connectivity and configuration."""
    settings = get_settings()
    db_ok, db_detail = check_database_health()
    gemini_configured = bool(
        settings.gemini_api_key
        and settings.gemini_api_key != "your_gemini_api_key_here"
    )
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": {"ok": db_ok, "detail": db_detail},
        "gemini_configured": gemini_configured,
        "environment": settings.environment,
    }
