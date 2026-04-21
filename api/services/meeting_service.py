"""
Anchor — Meeting & Tooling Service
Meeting action-item extractor, weekly status report generator, error log analyzer.
"""

from __future__ import annotations

import json
import logging

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta, timezone

from models.meeting import Meeting, MeetingActionItem
from models.task import Task
from models.note import Note
from models.enums import TaskStatus
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── Meeting Action-Item Extractor ────────────────────────────

MEETING_EXTRACT_SYSTEM = """You are a meeting assistant. Given a meeting transcript or notes,
extract all action items with owners and deadlines.

Respond ONLY with valid JSON:
{
  "summary": "2-3 sentence meeting summary",
  "action_items": [
    {
      "text": "What needs to be done",
      "owner": "Person responsible (or 'me' if self-assigned)",
      "deadline": "YYYY-MM-DD or null"
    }
  ]
}

Rules:
- Be specific about action items (not vague like "follow up")
- If no explicit deadline, set to null
- If no explicit owner, default to "me"
- Extract ALL action items, even implicit ones"""


async def extract_action_items(
    meeting_id: str,
    user_id: str,
    db: AsyncSession,
    transcript: str | None = None,
) -> dict:
    """
    Extract action items from a meeting transcript.
    Creates MeetingActionItem records and optionally links to Tasks.
    """
    # Get meeting
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.user_id == user_id)
    )
    meeting = result.scalar_one_or_none()
    if meeting is None:
        return {"error": "Meeting not found"}

    text = transcript or meeting.transcript_text or meeting.notes_md
    if not text:
        return {"error": "No transcript or notes to extract from"}

    # Store transcript if provided
    if transcript and not meeting.transcript_text:
        meeting.transcript_text = transcript

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="meeting.extract",
            messages=[
                {"role": "system", "content": MEETING_EXTRACT_SYSTEM},
                {"role": "user", "content": f"Meeting: {meeting.title}\n\nTranscript:\n{text[:3000]}"},
            ],
            user_id=user_id,
            temperature=0.2,
        )

        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(content)
    except Exception as e:
        logger.error(f"Action item extraction failed: {e}")
        return {"error": str(e)}

    # Store summary
    meeting.summary_md = data.get("summary", "")

    # Create action items
    items = data.get("action_items", [])
    created_items = []
    for item_data in items:
        action_item = MeetingActionItem(
            meeting_id=meeting_id,
            text=item_data.get("text", ""),
            owner=item_data.get("owner"),
            deadline=item_data.get("deadline"),
        )
        db.add(action_item)
        created_items.append(item_data)

    await db.flush()
    logger.info(f"Extracted {len(created_items)} action items from meeting {meeting_id}")

    return {
        "summary": data.get("summary", ""),
        "action_items": created_items,
        "count": len(created_items),
    }


# ── Meeting CRUD ─────────────────────────────────────────────

async def create_meeting(
    user_id: str,
    title: str,
    db: AsyncSession,
    notes_md: str | None = None,
    starts_at: str | None = None,
    ends_at: str | None = None,
    attendees: list[str] | None = None,
) -> Meeting:
    meeting = Meeting(
        user_id=user_id,
        title=title,
        notes_md=notes_md,
        starts_at=starts_at,
        ends_at=ends_at,
        attendees=attendees or [],
        source="manual",
    )
    db.add(meeting)
    await db.flush()
    return meeting


async def list_meetings(
    user_id: str, db: AsyncSession, limit: int = 20
) -> list[Meeting]:
    result = await db.execute(
        select(Meeting)
        .where(Meeting.user_id == user_id)
        .order_by(Meeting.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_meeting(
    meeting_id: str, user_id: str, db: AsyncSession
) -> Meeting | None:
    result = await db.execute(
        select(Meeting).where(Meeting.id == meeting_id, Meeting.user_id == user_id)
    )
    return result.scalar_one_or_none()


# ── Weekly Status Report Generator ───────────────────────────

STATUS_REPORT_SYSTEM = """You are a professional status report writer.
Given a week's activity data, generate a concise status report suitable for
sharing with a manager or team.

Format:
## Status Report — Week of [date]

### Completed
- bullet points of completed work

### In Progress
- bullet points of ongoing work

### Blockers
- any blockers or dependencies

### Next Week
- planned focus areas

Keep it professional, concise, and factual. Use past tense for completed items."""


async def generate_status_report(
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate a Friday status report from the week's activity."""
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)

    # Completed tasks
    completed_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.closed_at >= week_ago,
            Task.status == TaskStatus.DONE.value,
        )
    )
    completed = list(completed_result.scalars().all())

    # In-progress tasks
    doing_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.DOING.value,
        )
    )
    doing = list(doing_result.scalars().all())

    # Blocked tasks
    blocked_result = await db.execute(
        select(Task).where(
            Task.user_id == user_id,
            Task.status == TaskStatus.BLOCKED.value,
        )
    )
    blocked = list(blocked_result.scalars().all())

    # Build context
    context = f"""Week Activity:

Completed ({len(completed)}):
{chr(10).join(f'- {t.title}' for t in completed) if completed else '(none)'}

In Progress ({len(doing)}):
{chr(10).join(f'- {t.title}' for t in doing) if doing else '(none)'}

Blocked ({len(blocked)}):
{chr(10).join(f'- {t.title}: {t.description or "no description"}' for t in blocked) if blocked else '(none)'}
"""

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": STATUS_REPORT_SYSTEM},
                {"role": "user", "content": context},
            ],
            user_id=user_id,
            temperature=0.3,
        )
        return response.content
    except Exception as e:
        logger.error(f"Status report generation failed: {e}")
        return f"## Status Report\n\n{context}"


# ── Error Log Analyzer ───────────────────────────────────────

ERROR_ANALYZE_SYSTEM = """You are an expert debugger. Given an error trace/log,
provide:

1. **Root Cause** — what went wrong in 1-2 sentences
2. **Fix** — concrete steps to resolve
3. **Prevention** — how to avoid this in the future

If you recognize the error pattern, mention it. Be concise and actionable.
Use markdown formatting."""


async def analyze_error(
    user_id: str,
    error_text: str,
    db: AsyncSession,
) -> str:
    """Analyze an error trace — provide diagnosis + check past lessons."""
    # Search for related past lessons
    related_context = ""
    try:
        from services.rag_service import search_similar
        results = await search_similar(error_text[:500], user_id, top_k=3)
        if results:
            related_context = "\n\nRelated past lessons found:\n"
            for r in results:
                related_context += f"- {r['text'][:200]}\n"
    except Exception:
        pass

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="digest.weekly",
            messages=[
                {"role": "system", "content": ERROR_ANALYZE_SYSTEM},
                {"role": "user", "content": f"Analyze this error:\n\n```\n{error_text[:2000]}\n```{related_context}"},
            ],
            user_id=user_id,
            temperature=0.3,
        )
        return response.content
    except Exception as e:
        logger.error(f"Error analysis failed: {e}")
        return f"Analysis failed: {e}"
