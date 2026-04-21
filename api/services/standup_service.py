"""
Anchor — Standup Service
Daily standup CRUD with LLM-powered prompts.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career import Standup
from models.task import Task
from models.enums import TaskStatus
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)

STANDUP_PROMPT_SYSTEM = """You are the Anchor daily standup assistant for a data professional.
Based on their active tasks, generate a brief, encouraging standup prompt.
Include:
1. A summary of what was in progress yesterday
2. Suggested focus for today (based on priority + energy)
3. Any blocked items that need attention

Keep it to 3-4 short paragraphs. Be concise and action-oriented.
Use emoji sparingly but effectively."""


async def get_or_create_today_standup(
    user_id: str, db: AsyncSession
) -> Standup:
    """Get today's standup or create a new one."""
    today = date.today()
    result = await db.execute(
        select(Standup).where(
            Standup.user_id == user_id, Standup.date == today
        )
    )
    standup = result.scalar_one_or_none()

    if standup is None:
        standup = Standup(user_id=user_id, date=today)
        db.add(standup)
        await db.flush()

    return standup


async def generate_standup_prompt(
    user_id: str, db: AsyncSession
) -> str:
    """Generate an AI-powered standup prompt based on active tasks."""
    # Get active tasks for context
    result = await db.execute(
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.status.in_([
                TaskStatus.DOING.value,
                TaskStatus.BLOCKED.value,
                TaskStatus.TODO.value,
            ]),
        )
        .order_by(Task.priority.desc())
        .limit(10)
    )
    tasks = list(result.scalars().all())

    if not tasks:
        return "🌅 Good morning! You have no active tasks. Time to capture some work or check your inbox."

    # Build task context
    task_lines = []
    for t in tasks:
        task_lines.append(f"- [{t.status}] {t.title} (priority: {t.priority}, energy: {t.energy_required or 'unknown'})")

    task_context = "\n".join(task_lines)

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="standup.prompt",
            messages=[
                {"role": "system", "content": STANDUP_PROMPT_SYSTEM},
                {"role": "user", "content": f"Active tasks:\n{task_context}\n\nGenerate today's standup prompt."},
            ],
            user_id=user_id,
            temperature=0.7,
        )
        return response.content
    except Exception as e:
        logger.error(f"Failed to generate standup prompt: {e}")
        # Fallback to basic prompt
        doing = [t for t in tasks if t.status == TaskStatus.DOING.value]
        blocked = [t for t in tasks if t.status == TaskStatus.BLOCKED.value]

        prompt = "🌅 **Good morning!**\n\n"
        if doing:
            prompt += f"**In progress:** {', '.join(t.title[:40] for t in doing)}\n"
        if blocked:
            prompt += f"**⚠️ Blocked:** {', '.join(t.title[:40] for t in blocked)}\n"
        prompt += f"\nYou have {len(tasks)} active tasks. What's the plan for today?"
        return prompt


async def update_standup(
    user_id: str,
    db: AsyncSession,
    yesterday_md: str | None = None,
    today_md: str | None = None,
    blockers_md: str | None = None,
) -> Standup:
    """Update today's standup answers and auto-detect status changes."""
    standup = await get_or_create_today_standup(user_id, db)

    if yesterday_md is not None:
        standup.yesterday_md = yesterday_md
    if today_md is not None:
        standup.today_md = today_md
    if blockers_md is not None:
        standup.blockers_md = blockers_md

    await db.flush()

    # Auto-detect task status updates and blockers from answers
    all_text = "\n".join(filter(None, [yesterday_md, today_md, blockers_md]))
    if all_text.strip():
        try:
            await analyze_standup_answers(user_id, all_text, blockers_md, db)
        except Exception as e:
            logger.warning(f"Standup auto-detection failed (non-fatal): {e}")

    return standup


STANDUP_ANALYSIS_SYSTEM = """You are analyzing a daily standup answer from a data professional.
Given their active tasks and their standup text, extract:
1. status_updates: tasks that should change status based on what they wrote
2. new_blockers: new blocker items mentioned that aren't currently tracked

Respond ONLY with valid JSON:
{
  "status_updates": [
    {"task_title_match": "partial title match", "new_status": "done|doing|blocked|parked"}
  ],
  "new_blockers": [
    {"text": "description of the blocker"}
  ]
}

Rules:
- Only include status_updates if the text clearly indicates a task changed state
- "finished X" or "completed X" → done
- "started X" → doing
- "blocked on X" or "waiting for X" → blocked
- "paused X" or "put aside X" → parked
- If no changes detected, return empty arrays
- For task_title_match, use a substring that uniquely identifies the task"""


async def analyze_standup_answers(
    user_id: str,
    standup_text: str,
    blockers_text: str | None,
    db: AsyncSession,
) -> None:
    """
    Analyze standup answers to auto-detect:
    1. Task status transitions (e.g., "finished the pipeline fix" → mark done)
    2. New blocker items to create as captures
    """
    import json

    # Get active tasks for context
    result = await db.execute(
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.status.in_([
                TaskStatus.DOING.value,
                TaskStatus.BLOCKED.value,
                TaskStatus.TODO.value,
            ]),
        )
        .order_by(Task.priority.desc())
        .limit(20)
    )
    tasks = list(result.scalars().all())

    if not tasks:
        return

    task_context = "\n".join(
        f"- [{t.status}] \"{t.title}\"" for t in tasks
    )

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="standup.analyze",
            messages=[
                {"role": "system", "content": STANDUP_ANALYSIS_SYSTEM},
                {"role": "user", "content": f"Active tasks:\n{task_context}\n\nStandup answers:\n{standup_text}"},
            ],
            user_id=user_id,
            temperature=0.1,  # Low temp for structured extraction
        )

        # Parse JSON response
        content = response.content.strip()
        # Handle markdown code block wrapping
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()

        data = json.loads(content)
    except Exception as e:
        logger.warning(f"Standup analysis LLM call failed: {e}")
        return

    # Apply status updates
    updates_applied = 0
    for update in data.get("status_updates", []):
        match_str = update.get("task_title_match", "").lower()
        new_status = update.get("new_status", "")

        if not match_str or new_status not in ["done", "doing", "blocked", "parked"]:
            continue

        # Find matching task
        for task in tasks:
            if match_str in task.title.lower():
                old_status = task.status
                if old_status != new_status:
                    task.status = new_status
                    task.last_touched_at = datetime.now(timezone.utc)
                    if new_status in ["done", "parked"]:
                        task.closed_at = datetime.now(timezone.utc)
                        task.closed_reason = new_status
                    updates_applied += 1
                    logger.info(
                        f"Standup auto-update: '{task.title[:40]}' "
                        f"{old_status} → {new_status}"
                    )
                break

    # Create blocker captures
    blockers_created = 0
    for blocker in data.get("new_blockers", []):
        blocker_text = blocker.get("text", "").strip()
        if not blocker_text:
            continue

        from models.capture import Capture
        capture = Capture(
            user_id=user_id,
            raw_text=f"[BLOCKER from standup] {blocker_text}",
            channel="standup",
            resolved_entity_type="blocker",
        )
        db.add(capture)
        blockers_created += 1

    if updates_applied or blockers_created:
        await db.flush()
        logger.info(
            f"Standup analysis: {updates_applied} status updates, "
            f"{blockers_created} blockers created for user {user_id}"
        )

