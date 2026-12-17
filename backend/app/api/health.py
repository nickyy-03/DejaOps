from __future__ import annotations

from fastapi import APIRouter

from backend.app.config import get_settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
async def health_check() -> dict:
    """Return service status and non-secret configuration state."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "dejaops-backend",
        "environment": settings.app_env,
        "hindsight": {
            "base_url": settings.hindsight_base_url,
            "bank_id": settings.hindsight_bank_id,
            "configured": bool(settings.hindsight_api_key and not settings.hindsight_api_key.startswith("hs_your_")),
        },
        "groq": {
            "primary_model": settings.groq_primary_model,
            "fallback_model": settings.groq_fallback_model,
            "configured": bool(settings.groq_api_key and not settings.groq_api_key.startswith("gsk_your_")),
        },
    }
