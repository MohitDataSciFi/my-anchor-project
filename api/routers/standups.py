"""
Anchor — Standup Router
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.standup_service import (
    get_or_create_today_standup,
    generate_standup_prompt,
    update_standup,
)

router = APIRouter(prefix="/standups", tags=["standups"])


class StandupUpdate(BaseModel):
    yesterday_md: str | None = None
    today_md: str | None = None
    blockers_md: str | None = None


class StandupResponse(BaseModel):
    id: str
    date: str
    yesterday_md: str | None = None
    today_md: str | None = None
    blockers_md: str | None = None
    ai_prompt: str | None = None

    class Config:
        from_attributes = True


@router.get("/today", response_model=StandupResponse)
async def get_today_standup(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get today's standup with an AI-generated prompt."""
    standup = await get_or_create_today_standup(user.id, db)
    prompt = await generate_standup_prompt(user.id, db)

    return StandupResponse(
        id=standup.id,
        date=str(standup.date),
        yesterday_md=standup.yesterday_md,
        today_md=standup.today_md,
        blockers_md=standup.blockers_md,
        ai_prompt=prompt,
    )


@router.put("/today", response_model=StandupResponse)
async def update_today_standup(
    body: StandupUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update today's standup answers."""
    standup = await update_standup(
        user.id, db,
        yesterday_md=body.yesterday_md,
        today_md=body.today_md,
        blockers_md=body.blockers_md,
    )
    return StandupResponse(
        id=standup.id,
        date=str(standup.date),
        yesterday_md=standup.yesterday_md,
        today_md=standup.today_md,
        blockers_md=standup.blockers_md,
    )
