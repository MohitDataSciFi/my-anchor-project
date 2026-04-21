"""
Anchor — Note Expander Service
AI-powered note expansion, backlink extraction, and auto-tagging.
"""

from __future__ import annotations

import json
import logging
import re

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from models.note import Note
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── AI Expand ────────────────────────────────────────────────

EXPAND_SYSTEM = """You are a knowledge assistant for a data professional.
Given a note's existing markdown content and optional instructions,
expand the note with deeper context, explanations, or structured formatting.

Rules:
- Preserve ALL existing content — only ADD to it
- Use markdown formatting (headers, bullet points, code blocks)
- If the content is technical, add examples and gotchas
- If the content mentions a concept briefly, elaborate on it
- Add a "## Key Takeaways" section at the end if one doesn't exist
- Keep the same tone and style as the original"""


async def expand_note(
    note_id: str,
    user_id: str,
    db: AsyncSession,
    instructions: str | None = None,
) -> Note | None:
    """
    Use LLM to expand a note's content with deeper context.
    """
    result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = result.scalar_one_or_none()
    if note is None:
        return None

    content = note.content_md or ""
    if not content.strip():
        return note

    prompt = f"Expand this note:\n\n{content}"
    if instructions:
        prompt += f"\n\nSpecific instructions: {instructions}"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="note.expand",
            messages=[
                {"role": "system", "content": EXPAND_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            user_id=user_id,
            temperature=0.5,
        )

        note.content_md = response.content
        await db.flush()
        logger.info(f"Expanded note {note_id}")

        # Re-index after expansion
        try:
            from worker.tasks.rag_tasks import index_note
            index_note.delay(note.id, user_id)
        except Exception:
            pass

    except Exception as e:
        logger.error(f"Note expansion failed: {e}")
        raise RuntimeError(f"Expansion failed: {e}")

    return note


# ── Backlinks ────────────────────────────────────────────────

async def extract_backlinks(
    note_id: str,
    user_id: str,
    db: AsyncSession,
) -> list[dict]:
    """
    Scan a note's content for references to other notes (by title match)
    and return a list of backlink suggestions.
    """
    result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = result.scalar_one_or_none()
    if note is None:
        return []

    content = (note.content_md or "").lower()
    if not content:
        return []

    # Get all other notes for this user
    other_result = await db.execute(
        select(Note).where(
            Note.user_id == user_id,
            Note.id != note_id,
        ).limit(100)
    )
    other_notes = list(other_result.scalars().all())

    backlinks = []
    for other in other_notes:
        title_lower = other.title.lower()
        # Check if title appears in content (at least 3 chars to avoid false positives)
        if len(title_lower) >= 3 and title_lower in content:
            backlinks.append({
                "note_id": other.id,
                "title": other.title,
                "match_type": "title_in_content",
            })

    return backlinks


# ── Auto-Tags ────────────────────────────────────────────────

AUTOTAG_SYSTEM = """You are a tag extraction AI. Given a note's title and content,
suggest 3-5 descriptive tags. Respond ONLY with a JSON array of strings.
Example: ["python", "data-pipeline", "debugging"]

Rules:
- Use lowercase, hyphenated tags
- Focus on topics, technologies, and categories
- Be specific: "pandas-merge" not just "python"
- Include at most one category tag (e.g., "tutorial", "troubleshooting", "reference")"""


async def auto_tag_note(
    note_id: str,
    user_id: str,
    db: AsyncSession,
) -> Note | None:
    """
    Use LLM to automatically generate tags for a note.
    """
    result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = result.scalar_one_or_none()
    if note is None:
        return None

    content = f"Title: {note.title}\n\nContent:\n{(note.content_md or '')[:1500]}"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="note.expand",  # Reuse same routing
            messages=[
                {"role": "system", "content": AUTOTAG_SYSTEM},
                {"role": "user", "content": content},
            ],
            user_id=user_id,
            temperature=0.2,
        )

        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        tags = json.loads(text)

        if isinstance(tags, list):
            # Merge with existing tags
            existing = set(note.tags or [])
            new_tags = list(existing | set(tags))
            note.tags = new_tags[:10]  # Cap at 10 tags
            await db.flush()
            logger.info(f"Auto-tagged note {note_id}: {note.tags}")

    except Exception as e:
        logger.warning(f"Auto-tagging failed: {e}")

    return note
