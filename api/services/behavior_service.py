"""
Anchor — Behavioral Intelligence Service
Pattern detection, energy-based planning, cognitive load monitoring.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from collections import Counter

from sqlalchemy import select, func, case
from sqlalchemy.ext.asyncio import AsyncSession

from models.task import Task
from models.study import StudySession
from models.enums import TaskStatus
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── Pattern Detection ────────────────────────────────────────

async def detect_patterns(
    user_id: str,
    db: AsyncSession,
    window_days: int = 30,
) -> dict:
    """
    Analyze the user's task behavior over the past N days to detect patterns.
    Returns structured insights like:
    - Drop-off day (which day of the task lifecycle do they abandon it)
    - Peak productivity day of week
    - Average task duration
    - Stale rate
    - Common blockers
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)

    # All tasks created in window
    result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.created_at >= cutoff,
        )
    )
    tasks = list(result.scalars().all())

    if not tasks:
        return {"patterns": [], "message": "Not enough data yet."}

    # --- Analysis ---
    total = len(tasks)
    done = [t for t in tasks if t.status == TaskStatus.DONE.value]
    killed = [t for t in tasks if t.status == TaskStatus.KILLED.value]
    parked = [t for t in tasks if t.status == TaskStatus.PARKED.value]
    stale = [t for t in tasks if t.stale_at is not None]
    blocked = [t for t in tasks if t.status == TaskStatus.BLOCKED.value]

    # Closure rate
    closure_rate = round(len(done) / total * 100, 1) if total > 0 else 0

    # Average days to close
    close_durations = []
    for t in done:
        if t.closed_at and t.created_at:
            delta = (t.closed_at - t.created_at).days
            close_durations.append(delta)
    avg_days_to_close = round(sum(close_durations) / len(close_durations), 1) if close_durations else None

    # Drop-off analysis — when do tasks get killed/parked?
    drop_days = []
    for t in killed + parked:
        if t.closed_at and t.created_at:
            delta = (t.closed_at - t.created_at).days
            drop_days.append(delta)
    avg_drop_day = round(sum(drop_days) / len(drop_days), 1) if drop_days else None

    # Peak productivity day (tasks closed by day of week)
    day_counts = Counter()
    for t in done:
        if t.closed_at:
            day_counts[t.closed_at.strftime("%A")] += 1
    peak_day = day_counts.most_common(1)[0] if day_counts else None

    # Energy distribution
    energy_counts = Counter()
    for t in tasks:
        if t.energy_estimate:
            energy_counts[t.energy_estimate] += 1

    # Build patterns
    patterns = []

    if avg_drop_day is not None and avg_drop_day <= 4:
        patterns.append({
            "type": "drop_off",
            "severity": "warning",
            "message": f"You tend to abandon tasks around day {avg_drop_day}. Consider breaking large tasks into 2-day chunks.",
        })

    if closure_rate < 50:
        patterns.append({
            "type": "low_closure",
            "severity": "warning",
            "message": f"Your closure rate is {closure_rate}%. You're starting more than you're finishing.",
        })
    elif closure_rate >= 75:
        patterns.append({
            "type": "high_closure",
            "severity": "success",
            "message": f"Strong {closure_rate}% closure rate! You're finishing what you start. 💪",
        })

    if peak_day:
        patterns.append({
            "type": "peak_day",
            "severity": "info",
            "message": f"Your most productive day is {peak_day[0]} ({peak_day[1]} tasks closed).",
        })

    if len(stale) / total > 0.3 if total > 0 else False:
        patterns.append({
            "type": "stale_heavy",
            "severity": "warning",
            "message": f"{len(stale)} of {total} tasks went stale ({round(len(stale)/total*100)}%). Consider tighter deadlines.",
        })

    if len(blocked) > 3:
        patterns.append({
            "type": "blocked_pile",
            "severity": "danger",
            "message": f"{len(blocked)} blocked tasks. Unblocking these should be your top priority.",
        })

    return {
        "window_days": window_days,
        "total_tasks": total,
        "closure_rate": closure_rate,
        "avg_days_to_close": avg_days_to_close,
        "avg_drop_day": avg_drop_day,
        "peak_day": peak_day[0] if peak_day else None,
        "energy_distribution": dict(energy_counts),
        "stale_count": len(stale),
        "patterns": patterns,
    }


# ── Energy-Based Planning ────────────────────────────────────

ENERGY_SYSTEM = """You are a productivity coach. Given a user's current energy level
and their active tasks, suggest an optimal plan for today.

Rules:
- Match task difficulty to energy: high energy → complex tasks, low energy → admin/easy
- Suggest maximum 3 tasks for the day
- Consider deadlines and priority
- Be encouraging but realistic

Respond with a brief plan in markdown (max 150 words)."""


async def energy_plan(
    user_id: str,
    energy_level: str,
    db: AsyncSession,
) -> str:
    """
    Generate an energy-based work plan for today.
    energy_level: "high", "medium", "low"
    """
    # Get active tasks
    result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.status.in_([TaskStatus.TODO.value, TaskStatus.DOING.value]),
        ).order_by(Task.priority.asc()).limit(10)
    )
    tasks = list(result.scalars().all())

    if not tasks:
        return "🎉 No active tasks! Enjoy your free time or capture something new."

    task_list = "\n".join(
        f"- [{t.priority}] {t.title} (energy: {t.energy_estimate or 'unknown'}, status: {t.status})"
        for t in tasks
    )

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": ENERGY_SYSTEM},
                {"role": "user", "content": f"My energy level today: {energy_level}\n\nActive tasks:\n{task_list}"},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.error(f"Energy plan failed: {e}")
        # Fallback
        suggested = tasks[:3] if energy_level == "high" else tasks[:2]
        return f"📋 **Today's plan ({energy_level} energy):**\n" + "\n".join(
            f"- {t.title}" for t in suggested
        )


# ── Cognitive Load Monitor ───────────────────────────────────

async def cognitive_load_check(
    user_id: str,
    db: AsyncSession,
) -> dict:
    """
    Assess current cognitive load based on:
    - Active tasks (doing count)
    - Blocked tasks
    - Overdue items
    - Recent context switches
    """
    now = datetime.now(timezone.utc)

    # Doing count
    doing_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.DOING.value,
        )
    )
    doing_count = doing_result.scalar() or 0

    # Blocked count
    blocked_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.BLOCKED.value,
        )
    )
    blocked_count = blocked_result.scalar() or 0

    # Overdue count
    overdue_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status.in_([TaskStatus.TODO.value, TaskStatus.DOING.value]),
            Task.deadline < now,
        )
    )
    overdue_count = overdue_result.scalar() or 0

    # Total active
    active_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status.in_([TaskStatus.TODO.value, TaskStatus.DOING.value, TaskStatus.BLOCKED.value]),
        )
    )
    active_count = active_result.scalar() or 0

    # Compute load score (0-100)
    load_score = min(100, (
        (doing_count * 15) +
        (blocked_count * 10) +
        (overdue_count * 20) +
        (max(0, active_count - 5) * 5)
    ))

    # Determine level
    if load_score >= 70:
        level = "overloaded"
        advice = "🔴 You're overloaded. Consider parking low-priority items and focusing on 1-2 key tasks."
    elif load_score >= 40:
        level = "busy"
        advice = "🟡 Moderate load. Stay focused on your top priorities and avoid taking on new work."
    else:
        level = "manageable"
        advice = "🟢 Healthy load. You have bandwidth to take on new tasks."

    return {
        "load_score": load_score,
        "level": level,
        "doing": doing_count,
        "blocked": blocked_count,
        "overdue": overdue_count,
        "active_total": active_count,
        "advice": advice,
    }
