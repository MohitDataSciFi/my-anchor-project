"""
Anchor — Reading Queue Service
CRUD for reading items + "Walk me through it" AI flow.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.career import ReadingQueueItem
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── CRUD ─────────────────────────────────────────────────────

async def add_reading_item(
    user_id: str,
    title: str,
    db: AsyncSession,
    url: str | None = None,
    source_type: str | None = None,
    estimated_minutes: int | None = None,
) -> ReadingQueueItem:
    item = ReadingQueueItem(
        user_id=user_id,
        title=title,
        url=url,
        source_type=source_type,
        estimated_minutes=estimated_minutes,
    )
    db.add(item)
    await db.flush()
    return item


async def list_reading_items(
    user_id: str, db: AsyncSession,
    status_filter: str | None = None,
    limit: int = 50,
) -> list[ReadingQueueItem]:
    query = select(ReadingQueueItem).where(ReadingQueueItem.user_id == user_id)
    if status_filter:
        query = query.where(ReadingQueueItem.status == status_filter)
    query = query.order_by(ReadingQueueItem.added_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_reading_item(
    item_id: str, user_id: str, db: AsyncSession
) -> ReadingQueueItem | None:
    result = await db.execute(
        select(ReadingQueueItem).where(
            ReadingQueueItem.id == item_id,
            ReadingQueueItem.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def update_reading_item(
    item_id: str, user_id: str, db: AsyncSession, **kwargs
) -> ReadingQueueItem | None:
    item = await get_reading_item(item_id, user_id, db)
    if item is None:
        return None
    for k, v in kwargs.items():
        if hasattr(item, k):
            setattr(item, k, v)
    await db.flush()
    return item


async def start_reading(
    item_id: str, user_id: str, db: AsyncSession
) -> ReadingQueueItem | None:
    item = await get_reading_item(item_id, user_id, db)
    if item is None:
        return None
    item.status = "reading"
    item.started_at = datetime.now(timezone.utc)
    await db.flush()
    return item


async def finish_reading(
    item_id: str, user_id: str, db: AsyncSession,
    notes_md: str | None = None,
    actual_minutes: int | None = None,
) -> ReadingQueueItem | None:
    item = await get_reading_item(item_id, user_id, db)
    if item is None:
        return None
    item.status = "done"
    item.finished_at = datetime.now(timezone.utc)
    if notes_md:
        item.notes_md = notes_md
    if actual_minutes:
        item.actual_minutes = actual_minutes
    await db.flush()
    return item


async def delete_reading_item(
    item_id: str, user_id: str, db: AsyncSession
) -> bool:
    item = await get_reading_item(item_id, user_id, db)
    if item is None:
        return False
    await db.delete(item)
    await db.flush()
    return True


# ── "Walk me through it" AI Flow ─────────────────────────────

WALKTHROUGH_SYSTEM = """You are a learning guide. Given a reading item (article, paper, blog post, etc.),
walk the user through it step-by-step in a clear, conversational style.

Structure:
1. **TL;DR** — what is this about in 2 sentences
2. **Why it matters** — why should they care
3. **Key Ideas** — the 3-5 main takeaways, explained simply
4. **How to apply it** — practical next steps or connections to their work
5. **Questions to reflect on** — 2-3 questions to cement understanding

If the content is technical, include code examples or analogies.
Use markdown formatting. Keep it engaging — not a dry summary."""


async def walk_me_through(
    item_id: str,
    user_id: str,
    db: AsyncSession,
    paste_content: str | None = None,
) -> str:
    """
    AI-guided walkthrough of a reading item.
    Uses pasted content or the item's notes/URL title as context.
    """
    item = await get_reading_item(item_id, user_id, db)
    if item is None:
        return "Reading item not found."

    context = f"Title: {item.title}\n"
    if item.url:
        context += f"URL: {item.url}\n"
    if item.source_type:
        context += f"Type: {item.source_type}\n"

    if paste_content:
        context += f"\nContent:\n{paste_content[:3000]}"
    elif item.notes_md:
        context += f"\nNotes:\n{item.notes_md[:2000]}"
    else:
        context += "\n(No content pasted — generate a walkthrough based on the title)"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": WALKTHROUGH_SYSTEM},
                {"role": "user", "content": f"Walk me through this:\n\n{context}"},
            ],
            user_id=user_id,
            temperature=0.5,
        )

        # Store the summary on the item
        item.summary_md = response.content
        await db.flush()

        return response.content
    except Exception as e:
        logger.error(f"Walkthrough failed: {e}")
        return f"Walkthrough generation failed: {e}"
