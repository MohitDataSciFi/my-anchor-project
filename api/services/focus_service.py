"""
Anchor — Focus Service
Quiet hours enforcement, vacation mode, and interruption tracking.
All notification dispatches must check should_send() first.
"""

from __future__ import annotations

import logging
from datetime import datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.focus import UserQuietHours, UserVacation

logger = logging.getLogger(__name__)


async def should_send(user_id: str, db: AsyncSession) -> bool:
    """
    Check if a notification should be sent right now.
    Returns False if user is in quiet hours or on vacation.
    """
    # Check vacation mode
    vacation = await db.execute(
        select(UserVacation).where(
            UserVacation.user_id == user_id,
            UserVacation.active == True,
        )
    )
    if vacation.scalar_one_or_none() is not None:
        now = datetime.now(timezone.utc)
        vac = vacation.scalar_one_or_none()
        # Re-query since we consumed the result
        vac_result = await db.execute(
            select(UserVacation).where(
                UserVacation.user_id == user_id,
                UserVacation.active == True,
            )
        )
        vac = vac_result.scalar_one_or_none()
        if vac and (vac.end_date is None or vac.end_date >= now.date()):
            logger.info(f"User {user_id} is on vacation — suppressing notification")
            return False

    # Check quiet hours
    now = datetime.now(timezone.utc).time()
    result = await db.execute(
        select(UserQuietHours).where(
            UserQuietHours.user_id == user_id,
            UserQuietHours.enabled == True,
        )
    )
    quiet_hours = result.scalar_one_or_none()

    if quiet_hours:
        start = quiet_hours.start_time
        end = quiet_hours.end_time

        if start <= end:
            # Same-day range (e.g., 22:00 - 23:00)
            if start <= now <= end:
                logger.info(f"User {user_id} in quiet hours — suppressing notification")
                return False
        else:
            # Overnight range (e.g., 22:00 - 07:00)
            if now >= start or now <= end:
                logger.info(f"User {user_id} in quiet hours — suppressing notification")
                return False

    return True


async def get_quiet_hours(user_id: str, db: AsyncSession) -> dict | None:
    """Get user's quiet hours settings."""
    result = await db.execute(
        select(UserQuietHours).where(UserQuietHours.user_id == user_id)
    )
    qh = result.scalar_one_or_none()
    if qh is None:
        return None
    return {
        "id": qh.id,
        "start_time": str(qh.start_time),
        "end_time": str(qh.end_time),
        "enabled": qh.enabled,
    }


async def set_quiet_hours(
    user_id: str,
    start_time: str,
    end_time: str,
    enabled: bool,
    db: AsyncSession,
) -> dict:
    """Set or update quiet hours."""
    result = await db.execute(
        select(UserQuietHours).where(UserQuietHours.user_id == user_id)
    )
    qh = result.scalar_one_or_none()

    start = time.fromisoformat(start_time)
    end = time.fromisoformat(end_time)

    if qh is None:
        qh = UserQuietHours(
            user_id=user_id,
            start_time=start,
            end_time=end,
            enabled=enabled,
        )
        db.add(qh)
    else:
        qh.start_time = start
        qh.end_time = end
        qh.enabled = enabled

    await db.flush()
    return {
        "id": qh.id,
        "start_time": str(qh.start_time),
        "end_time": str(qh.end_time),
        "enabled": qh.enabled,
    }


async def toggle_vacation(
    user_id: str,
    active: bool,
    end_date: str | None,
    db: AsyncSession,
) -> dict:
    """Toggle vacation mode on/off."""
    result = await db.execute(
        select(UserVacation).where(UserVacation.user_id == user_id)
    )
    vac = result.scalar_one_or_none()

    if vac is None:
        vac = UserVacation(
            user_id=user_id,
            active=active,
        )
        db.add(vac)
    else:
        vac.active = active

    if end_date:
        from datetime import date as date_type
        vac.end_date = date_type.fromisoformat(end_date)

    await db.flush()
    return {
        "id": vac.id,
        "active": vac.active,
        "end_date": str(vac.end_date) if vac.end_date else None,
    }
