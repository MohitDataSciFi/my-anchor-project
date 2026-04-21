"""
Anchor — Focus Router
Quiet hours and vacation mode management.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.focus_service import (
    get_quiet_hours,
    set_quiet_hours,
    toggle_vacation,
)

router = APIRouter(prefix="/focus", tags=["focus"])


class QuietHoursUpdate(BaseModel):
    start_time: str  # "22:00"
    end_time: str    # "07:00"
    enabled: bool = True


class VacationToggle(BaseModel):
    active: bool
    end_date: str | None = None  # "2024-01-20"


@router.get("/quiet-hours")
async def get_quiet_hours_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get quiet hours settings."""
    result = await get_quiet_hours(user.id, db)
    return result or {"start_time": "22:00", "end_time": "07:00", "enabled": False}


@router.put("/quiet-hours")
async def set_quiet_hours_endpoint(
    body: QuietHoursUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Set or update quiet hours."""
    return await set_quiet_hours(
        user.id, body.start_time, body.end_time, body.enabled, db
    )


@router.put("/vacation")
async def toggle_vacation_endpoint(
    body: VacationToggle,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Toggle vacation mode on/off."""
    return await toggle_vacation(user.id, body.active, body.end_date, db)
