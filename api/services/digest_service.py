"""
Anchor — Digest Service
Weekly learning digest and context packs for task open.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.task import Task
from models.note import Note
from models.study import StudySession, StudyTopic
from models.career import Lesson
from models.enums import TaskStatus
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


WEEKLY_DIGEST_SYSTEM = """You are the Anchor weekly review assistant for a data professional.
Given their activity summary from the past 7 days, generate a thoughtful weekly digest.

Include:
1. 🏆 Wins — tasks completed, what went well
2. 📚 What you learned — lessons and notes created
3. 🎓 Study progress — topics studied and hours logged
4. ⚠️ Watch out — stale items, blockers, neglected areas
5. 🎯 Suggested focus for next week

Keep it to 5-7 short paragraphs. Be encouraging but honest.
Use markdown formatting."""


async def generate_weekly_digest(
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate a weekly review digest for the past 7 days."""
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    # 1. Tasks completed this week
    completed_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.closed_at >= week_ago,
            Task.status == TaskStatus.DONE.value,
        )
    )
    completed = list(completed_result.scalars().all())

    # 2. Notes created this week
    notes_result = await db.execute(
        select(Note).where(
            Note.user_id == user_id,
            Note.created_at >= week_ago,
        )
    )
    notes = list(notes_result.scalars().all())

    # 3. Lessons recorded this week
    lessons_result = await db.execute(
        select(Lesson).where(
            Lesson.user_id == user_id,
            Lesson.created_at >= week_ago,
        )
    )
    lessons = list(lessons_result.scalars().all())

    # 4. Study sessions this week
    sessions_result = await db.execute(
        select(
            func.sum(StudySession.duration_minutes),
            func.count(StudySession.id),
        ).where(
            StudySession.user_id == user_id,
            StudySession.started_at >= week_ago,
        )
    )
    session_row = sessions_result.one()
    study_minutes = session_row[0] or 0
    session_count = session_row[1] or 0

    # 5. Currently active tasks
    active_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.status.in_([
                TaskStatus.TODO.value,
                TaskStatus.DOING.value,
                TaskStatus.BLOCKED.value,
            ]),
        )
    )
    active_count = active_result.scalar() or 0

    # 6. Blocked tasks
    blocked_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.BLOCKED.value,
        )
    )
    blocked = list(blocked_result.scalars().all())

    # Build summary context
    summary = f"""Weekly Activity Summary (past 7 days):

Tasks Completed: {len(completed)}
{chr(10).join(f'  - {t.title[:60]}' for t in completed[:10]) if completed else '  (none)'}

Notes Created: {len(notes)}
{chr(10).join(f'  - {n.title[:60]}' for n in notes[:5]) if notes else '  (none)'}

Lessons Learned: {len(lessons)}
{chr(10).join(f'  - {l.lesson_text[:60]}' for l in lessons[:5]) if lessons else '  (none)'}

Study: {round(study_minutes / 60, 1)} hours across {session_count} sessions

Active Tasks: {active_count}
Blocked: {len(blocked)}
{chr(10).join(f'  - {t.title[:60]}' for t in blocked[:3]) if blocked else '  (none)'}
"""

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": WEEKLY_DIGEST_SYSTEM},
                {"role": "user", "content": summary},
            ],
            user_id=user_id,
            temperature=0.7,
        )
        return response.content
    except Exception as e:
        logger.error(f"Weekly digest generation failed: {e}")
        # Fallback to raw summary
        return f"📊 **Weekly Summary**\n\n{summary}"


CONTEXT_PACK_SYSTEM = """You are the Anchor context assistant. Given a task and related notes/lessons,
generate a brief context pack to help the user resume work quickly.

Include:
1. What this task is about (1-2 sentences)
2. Relevant notes/lessons found
3. Suggested approach for today

Keep it to 3-4 short paragraphs. Be concise."""


async def get_context_pack(
    task_id: str,
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate a context pack when opening a task — surfaces related knowledge."""
    from services.rag_service import search_similar

    # Get the task
    task_result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    task = task_result.scalar_one_or_none()
    if task is None:
        return ""

    # Search for related knowledge
    search_query = f"{task.title} {task.description or ''} {task.outcome}"
    try:
        related = await search_similar(search_query, user_id, top_k=3)
    except Exception:
        related = []

    context = f"Task: {task.title}\nOutcome: {task.outcome}\nDescription: {task.description or 'N/A'}\n"

    if related:
        context += "\nRelated knowledge found:\n"
        for r in related:
            context += f"- [{r['metadata'].get('doc_type', 'note')}] {r['text'][:200]}\n"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",  # Reuse same routing
            messages=[
                {"role": "system", "content": CONTEXT_PACK_SYSTEM},
                {"role": "user", "content": context},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.warning(f"Context pack generation failed: {e}")
        return f"📋 **{task.title}**\n\nOutcome: {task.outcome}"
