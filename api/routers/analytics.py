"""
Anchor — Analytics & Behavioral Intelligence Router
Pattern detection, energy planning, cognitive load, and analytics endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.behavior_service import (
    detect_patterns,
    energy_plan,
    cognitive_load_check,
)

router = APIRouter(prefix="/analytics", tags=["analytics"])


class EnergyRequest(BaseModel):
    energy_level: str = "medium"  # high | medium | low


@router.get("/patterns")
async def get_patterns_endpoint(
    window_days: int = Query(30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Detect behavioral patterns from task history."""
    result = await detect_patterns(user.id, db, window_days=window_days)
    return result


@router.post("/energy-plan")
async def energy_plan_endpoint(
    body: EnergyRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate an energy-based work plan for today."""
    plan = await energy_plan(user.id, body.energy_level, db)
    return {"plan": plan, "energy_level": body.energy_level}


@router.get("/cognitive-load")
async def cognitive_load_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Check your current cognitive load score."""
    load = await cognitive_load_check(user.id, db)
    return load


# ── Full Dashboard Analytics ─────────────────────────────────

@router.get("/dashboard")
async def dashboard_endpoint(
    days: int = Query(30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Full analytics dashboard — completion rate, task aging, study hours, patterns."""
    from datetime import datetime, timedelta, timezone
    from sqlalchemy import select, func
    from models.task import Task
    from models.study import StudySession
    from models.enums import TaskStatus

    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    now = datetime.now(timezone.utc)

    # Completion rate
    completed = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user.id, Task.closed_at >= cutoff,
            Task.status == TaskStatus.DONE.value,
        )
    )
    created = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user.id, Task.created_at >= cutoff,
        )
    )
    comp_count = completed.scalar() or 0
    cre_count = created.scalar() or 0
    closure_rate = round(comp_count / cre_count * 100, 1) if cre_count > 0 else 0

    # Task aging — average days active for open tasks
    open_tasks = await db.execute(
        select(Task.created_at).where(
            Task.user_id == user.id,
            Task.status.in_([TaskStatus.TODO.value, TaskStatus.DOING.value]),
        )
    )
    ages = [(now - row[0]).days for row in open_tasks.all()]
    avg_age = round(sum(ages) / len(ages), 1) if ages else 0

    # Study heatmap — hours per day for the period
    study_daily = await db.execute(
        select(
            func.date_trunc("day", StudySession.started_at).label("day"),
            func.sum(StudySession.duration_minutes).label("minutes"),
        ).where(
            StudySession.user_id == user.id,
            StudySession.started_at >= cutoff,
        ).group_by("day").order_by("day")
    )
    heatmap = [
        {"date": str(row.day.date()) if row.day else "", "hours": round((row.minutes or 0) / 60, 1)}
        for row in study_daily.all()
    ]

    # Active breakdown
    status_counts = await db.execute(
        select(Task.status, func.count(Task.id)).where(
            Task.user_id == user.id,
            Task.status.in_([
                TaskStatus.TODO.value, TaskStatus.DOING.value,
                TaskStatus.BLOCKED.value, TaskStatus.PARKED.value,
            ]),
        ).group_by(Task.status)
    )
    breakdown = {row[0]: row[1] for row in status_counts.all()}

    # Load patterns + cognitive load
    patterns = await detect_patterns(user.id, db, window_days=days)
    load = await cognitive_load_check(user.id, db)

    return {
        "period_days": days,
        "completion_rate": closure_rate,
        "tasks_completed": comp_count,
        "tasks_created": cre_count,
        "avg_task_age_days": avg_age,
        "status_breakdown": breakdown,
        "study_heatmap": heatmap,
        "cognitive_load": load,
        "patterns": patterns.get("patterns", []),
    }


@router.get("/llm-health")
async def llm_health_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Live LLM key health panel — status per provider."""
    from sqlalchemy import select, func, Integer
    from models.llm import LLMKey, LLMCall
    from datetime import datetime, timedelta, timezone

    now = datetime.now(timezone.utc)
    day_ago = now - timedelta(days=1)

    # Get all keys
    keys_result = await db.execute(select(LLMKey))
    keys = list(keys_result.scalars().all())

    providers = {}
    for key in keys:
        provider = key.provider
        if provider not in providers:
            providers[provider] = {
                "provider": provider,
                "total_keys": 0,
                "active_keys": 0,
                "exhausted_keys": 0,
                "calls_24h": 0,
                "errors_24h": 0,
                "status": "unknown",
            }

        providers[provider]["total_keys"] += 1
        if key.status == "active":
            providers[provider]["active_keys"] += 1
        elif key.status == "exhausted":
            providers[provider]["exhausted_keys"] += 1

    # Get call stats per provider (last 24h)
    calls_result = await db.execute(
        select(
            LLMCall.provider,
            func.count(LLMCall.id),
            func.sum(func.cast(LLMCall.status == "error", Integer)).label("errors"),
        ).where(LLMCall.created_at >= day_ago)
        .group_by(LLMCall.provider)
    )

    for row in calls_result.all():
        if row[0] in providers:
            providers[row[0]]["calls_24h"] = row[1] or 0
            providers[row[0]]["errors_24h"] = row[2] or 0

    # Compute status traffic light
    for p in providers.values():
        if p["active_keys"] == 0:
            p["status"] = "red"
        elif p["active_keys"] < p["total_keys"] * 0.5:
            p["status"] = "yellow"
        else:
            p["status"] = "green"

    return {"providers": list(providers.values())}
