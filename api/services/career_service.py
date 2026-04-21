"""
Anchor — Career Service
Monthly Historian, Career Log (brag doc), Quarterly Summary, Interruption Log.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.task import Task
from models.career import Lesson, StatusReport
from models.note import Note
from models.study import StudySession
from models.focus import FocusSession, Interruption
from models.enums import TaskStatus
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── Career Log (Auto-Built Brag Doc) ────────────────────────

BRAG_DOC_SYSTEM = """You are a career coach. Given a professional's accomplishments,
generate a polished "brag doc" — a career achievement log.

Format each entry as:
## [Month/Quarter]
- **Impact:** What was achieved and its business impact
- **Skills:** Technologies/skills demonstrated
- **Metrics:** Quantifiable results (if available)

Keep it professional, concise, and impactful. Use past tense.
Order from most recent to oldest."""


async def generate_brag_doc(
    user_id: str,
    db: AsyncSession,
    months: int = 6,
) -> str:
    """Generate an auto-built brag doc from lessons, completed tasks, and study hours."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=months * 30)

    # Completed tasks
    tasks_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.closed_at >= cutoff,
            Task.status == TaskStatus.DONE.value,
        ).order_by(Task.closed_at.desc())
    )
    completed = list(tasks_result.scalars().all())

    # Lessons
    lessons_result = await db.execute(
        select(Lesson).where(
            Lesson.user_id == user_id,
            Lesson.created_at >= cutoff,
        ).order_by(Lesson.created_at.desc())
    )
    lessons = list(lessons_result.scalars().all())

    # Study hours
    study_result = await db.execute(
        select(func.sum(StudySession.duration_minutes)).where(
            StudySession.user_id == user_id,
            StudySession.started_at >= cutoff,
        )
    )
    study_minutes = study_result.scalar() or 0

    # Build context
    context = f"Career data from the past {months} months:\n\n"
    context += f"Tasks completed: {len(completed)}\n"
    for t in completed[:20]:
        context += f"- {t.title}\n"

    context += f"\nLessons learned: {len(lessons)}\n"
    for l in lessons[:10]:
        context += f"- {l.text[:100]}\n"
        if l.impact_tags:
            context += f"  Impact: {', '.join(l.impact_tags)}\n"

    context += f"\nStudy hours: {round(study_minutes / 60, 1)}h\n"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": BRAG_DOC_SYSTEM},
                {"role": "user", "content": context},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.error(f"Brag doc generation failed: {e}")
        return f"## Career Log\n\n{context}"


# ── Monthly Historian ────────────────────────────────────────

MONTHLY_SYSTEM = """You are a monthly review agent. Given a month's activity data,
write a retrospective that captures:

1. **Key Accomplishments** — what was shipped/completed
2. **Knowledge Gained** — new skills, lessons learned
3. **Patterns Noticed** — productivity trends, recurring blockers
4. **Next Month Focus** — suggested priorities

Keep it to 1 page. Be specific with numbers where possible.
Use markdown formatting."""


async def generate_monthly_review(
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate a monthly retrospective."""
    month_ago = datetime.now(timezone.utc) - timedelta(days=30)

    # Stats
    completed_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.closed_at >= month_ago,
            Task.status == TaskStatus.DONE.value,
        )
    )
    completed_count = completed_result.scalar() or 0

    lessons_result = await db.execute(
        select(Lesson).where(
            Lesson.user_id == user_id,
            Lesson.created_at >= month_ago,
        )
    )
    lessons = list(lessons_result.scalars().all())

    notes_result = await db.execute(
        select(func.count(Note.id)).where(
            Note.user_id == user_id,
            Note.created_at >= month_ago,
        )
    )
    notes_count = notes_result.scalar() or 0

    study_result = await db.execute(
        select(func.sum(StudySession.duration_minutes)).where(
            StudySession.user_id == user_id,
            StudySession.started_at >= month_ago,
        )
    )
    study_minutes = study_result.scalar() or 0

    context = f"""Monthly activity:
- Tasks completed: {completed_count}
- Notes created: {notes_count}
- Lessons learned: {len(lessons)}
- Study hours: {round(study_minutes / 60, 1)}h

Lessons:
{chr(10).join(f'- {l.text[:100]}' for l in lessons[:10]) if lessons else '(none)'}
"""

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": MONTHLY_SYSTEM},
                {"role": "user", "content": context},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.error(f"Monthly review failed: {e}")
        return f"## Monthly Review\n\n{context}"


# ── Quarterly Summary + Interview Prep ───────────────────────

INTERVIEW_PREP_SYSTEM = """You are a career coach preparing someone for a performance review
or job interview. Given their quarterly accomplishments, generate:

1. **STAR Stories** — 3 Situation-Task-Action-Result stories from their work
2. **Key Metrics** — quantifiable achievements
3. **Growth Areas** — skills developed
4. **Talking Points** — 5 bullet points for an interview/review

Be specific, use their actual data. Professional tone."""


async def quarterly_interview_prep(
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate quarterly summary + interview prep talking points."""
    quarter_ago = datetime.now(timezone.utc) - timedelta(days=90)

    tasks_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.closed_at >= quarter_ago,
            Task.status == TaskStatus.DONE.value,
        ).limit(30)
    )
    tasks = list(tasks_result.scalars().all())

    lessons_result = await db.execute(
        select(Lesson).where(
            Lesson.user_id == user_id,
            Lesson.created_at >= quarter_ago,
        )
    )
    lessons = list(lessons_result.scalars().all())

    context = f"""Quarterly data (past 90 days):

Completed tasks ({len(tasks)}):
{chr(10).join(f'- {t.title}' for t in tasks[:15])}

Lessons ({len(lessons)}):
{chr(10).join(f'- {l.text[:80]}' for l in lessons[:10])}
"""

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": INTERVIEW_PREP_SYSTEM},
                {"role": "user", "content": context},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.error(f"Interview prep failed: {e}")
        return f"## Quarterly Summary\n\n{context}"


# ── Interruption Log + Focus Analytics ───────────────────────

async def get_focus_analytics(
    user_id: str,
    db: AsyncSession,
    days: int = 30,
) -> dict:
    """Analyze focus sessions and interruptions."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    # Focus sessions
    focus_result = await db.execute(
        select(
            func.count(FocusSession.id),
            func.sum(FocusSession.duration_minutes),
        ).where(
            FocusSession.user_id == user_id,
            FocusSession.started_at >= cutoff,
        )
    )
    focus_row = focus_result.one()
    focus_count = focus_row[0] or 0
    focus_minutes = focus_row[1] or 0

    # Interruptions
    interrupt_result = await db.execute(
        select(
            func.count(Interruption.id),
        ).where(
            Interruption.user_id == user_id,
            Interruption.created_at >= cutoff,
        )
    )
    interrupt_count = interrupt_result.scalar() or 0

    # Study sessions
    study_result = await db.execute(
        select(
            func.count(StudySession.id),
            func.sum(StudySession.duration_minutes),
        ).where(
            StudySession.user_id == user_id,
            StudySession.started_at >= cutoff,
        )
    )
    study_row = study_result.one()
    study_count = study_row[0] or 0
    study_minutes = study_row[1] or 0

    # Completion rate
    completed_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.closed_at >= cutoff,
            Task.status == TaskStatus.DONE.value,
        )
    )
    completed = completed_result.scalar() or 0

    created_result = await db.execute(
        select(func.count(Task.id)).where(
            Task.user_id == user_id,
            Task.created_at >= cutoff,
        )
    )
    created = created_result.scalar() or 0

    closure_rate = round(completed / created * 100, 1) if created > 0 else 0

    return {
        "period_days": days,
        "focus_sessions": focus_count,
        "focus_hours": round(focus_minutes / 60, 1),
        "study_sessions": study_count,
        "study_hours": round(study_minutes / 60, 1),
        "interruptions": interrupt_count,
        "interruptions_per_focus": round(
            interrupt_count / focus_count, 1
        ) if focus_count > 0 else 0,
        "tasks_completed": completed,
        "tasks_created": created,
        "closure_rate": closure_rate,
    }
