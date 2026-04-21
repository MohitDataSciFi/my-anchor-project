"""
Anchor — LLM Settings Router
Exposes key health, traffic lights, and call stats for the Settings UI.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.llm_router import get_llm_router

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/llm")
async def get_llm_health(user: User = Depends(get_current_user)):
    """
    Returns per-provider key health with traffic-light indicators.
    🟢 active | 🟡 cooling | 🔴 dead | ⚫ capped
    """
    llm = get_llm_router()
    health = llm.get_health()

    providers = []
    for provider, data in health.items():
        stats = data["stats"]
        keys = data["keys"]
        providers.append({
            "provider": provider,
            "total_keys": stats["total"],
            "active_keys": stats["active"],
            "cooling_keys": stats["cooling"],
            "dead_keys": stats["dead"],
            "capped_keys": stats["capped"],
            "total_tokens_today": sum(k["tokens_today"] for k in keys),
            "keys": [
                {
                    "key_hash": k["key_hash"],
                    "status": k["status"],
                    "indicator": {
                        "active": "🟢",
                        "cooling": "🟡",
                        "dead": "🔴",
                        "capped": "⚫",
                    }.get(k["status"], "❓"),
                    "tokens_today": k["tokens_today"],
                    "errors_today": k["errors_today"],
                    "last_used_at": k["last_used_at"],
                }
                for k in keys
            ],
        })

    return {
        "providers": providers,
        "total_calls_today": 0,  # TODO: query llm_calls table
        "estimated_cost_today_usd": 0.0,
    }
