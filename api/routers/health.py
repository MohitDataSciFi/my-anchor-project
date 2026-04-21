"""
Anchor — Health Check Router
"""

from fastapi import APIRouter
from core.config import get_settings

router = APIRouter(tags=["health"])
settings = get_settings()


@router.get("/health")
async def health_check():
    """Basic health check — returns app status and configured providers."""
    from services.llm_router import get_llm_router

    llm = get_llm_router()
    health = llm.get_health()

    providers_status = {}
    for provider, data in health.items():
        stats = data["stats"]
        providers_status[provider] = {
            "total_keys": stats["total"],
            "active_keys": stats["active"],
            "status": "healthy" if stats["active"] > 0 else "degraded",
        }

    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "providers": providers_status,
    }
