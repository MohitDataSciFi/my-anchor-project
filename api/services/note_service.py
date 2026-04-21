"""
Anchor — Note Service
CRUD for notes with automatic RAG indexing.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.note import Note

logger = logging.getLogger(__name__)


def _trigger_index(note_id: str, user_id: str):
    """Fire-and-forget Celery task to index a note in Pinecone."""
    try:
        from worker.tasks.rag_tasks import index_note
        index_note.delay(note_id, user_id)
        logger.info(f"RAG index triggered for note {note_id}")
    except Exception as e:
        # Don't fail the main operation if Celery/Redis is down
        logger.warning(f"Failed to trigger RAG index for note {note_id}: {e}")


def _trigger_delete_index(note_id: str, user_id: str):
    """Fire-and-forget Celery task to remove a note from Pinecone."""
    try:
        from worker.tasks.rag_tasks import delete_note_index
        delete_note_index.delay(note_id, user_id)
    except Exception as e:
        logger.warning(f"Failed to trigger RAG delete for note {note_id}: {e}")


async def create_note(
    user_id: str,
    title: str,
    content_md: str,
    db: AsyncSession,
    project_id: str | None = None,
    tags: list[str] | None = None,
    source_task_id: str | None = None,
) -> Note:
    """Create a note and trigger RAG indexing."""
    note = Note(
        user_id=user_id,
        title=title,
        content_md=content_md,
        project_id=project_id,
        tags=tags or [],
        source_task_id=source_task_id,
    )
    db.add(note)
    await db.flush()

    # Trigger async RAG indexing
    _trigger_index(note.id, user_id)

    logger.info(f"Note created: {note.id} — {title[:50]}")
    return note


async def update_note(
    note_id: str,
    user_id: str,
    db: AsyncSession,
    **updates,
) -> Note | None:
    """Update a note and re-index in RAG."""
    result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = result.scalar_one_or_none()
    if note is None:
        return None

    for key, value in updates.items():
        if value is not None and hasattr(note, key):
            setattr(note, key, value)

    await db.flush()

    # Re-index the updated note
    _trigger_index(note.id, user_id)

    return note


async def get_note(note_id: str, user_id: str, db: AsyncSession) -> Note | None:
    """Get a single note."""
    result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def list_notes(
    user_id: str,
    db: AsyncSession,
    project_id: str | None = None,
    tag: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Note], int]:
    """List notes with optional filters."""
    query = select(Note).where(Note.user_id == user_id)

    if project_id:
        query = query.where(Note.project_id == project_id)
    if tag:
        query = query.where(Note.tags.contains([tag]))

    # Count
    count_q = select(func.count(Note.id)).where(Note.user_id == user_id)
    if project_id:
        count_q = count_q.where(Note.project_id == project_id)
    count_result = await db.execute(count_q)
    total = count_result.scalar_one()

    # Fetch
    query = query.order_by(Note.updated_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    notes = list(result.scalars().all())

    return notes, total


async def delete_note(note_id: str, user_id: str, db: AsyncSession) -> bool:
    """Delete a note and remove from RAG index."""
    note = await get_note(note_id, user_id, db)
    if note is None:
        return False

    await db.delete(note)
    await db.flush()

    # Remove from RAG
    _trigger_delete_index(note_id, user_id)

    return True
