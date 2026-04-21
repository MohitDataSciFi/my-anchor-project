"""
Anchor — RAG Indexing Celery Tasks
Async background tasks for embedding and indexing documents.
"""

import asyncio
import logging

from worker.celery_app import celery

logger = logging.getLogger(__name__)


def run_async(coro):
    """Run an async function from a sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery.task(name="worker.tasks.rag_tasks.index_note", bind=True, max_retries=3)
def index_note(self, note_id: str, user_id: str):
    """Index a note into Pinecone (background task)."""
    try:
        run_async(_index_note(note_id, user_id))
    except Exception as exc:
        logger.error(f"Failed to index note {note_id}: {exc}")
        self.retry(exc=exc, countdown=30)


async def _index_note(note_id: str, user_id: str):
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.note import Note
    from services.rag_service import index_document

    async with async_session_factory() as db:
        result = await db.execute(
            select(Note).where(Note.id == note_id, Note.user_id == user_id)
        )
        note = result.scalar_one_or_none()
        if note is None:
            logger.warning(f"Note {note_id} not found for indexing")
            return

        # Build indexable text: title + content
        text = f"{note.title}\n\n{note.content_md or ''}"
        if not text.strip():
            return

        metadata = {
            "doc_type": "note",
            "doc_id": note_id,
            "title": note.title,
            "project_id": note.project_id or "",
            "tags": ",".join(note.tags or []),
            "source_task_id": note.source_task_id or "",
        }

        chunks = await index_document(note_id, text, metadata, user_id)
        logger.info(f"Indexed note {note_id}: {chunks} chunks")


@celery.task(name="worker.tasks.rag_tasks.index_lesson", bind=True, max_retries=3)
def index_lesson(self, lesson_id: str, user_id: str):
    """Index a lesson into Pinecone (background task)."""
    try:
        run_async(_index_lesson(lesson_id, user_id))
    except Exception as exc:
        logger.error(f"Failed to index lesson {lesson_id}: {exc}")
        self.retry(exc=exc, countdown=30)


async def _index_lesson(lesson_id: str, user_id: str):
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.career import Lesson
    from models.task import Task
    from services.rag_service import index_document

    async with async_session_factory() as db:
        result = await db.execute(
            select(Lesson).where(Lesson.id == lesson_id, Lesson.user_id == user_id)
        )
        lesson = result.scalar_one_or_none()
        if lesson is None:
            logger.warning(f"Lesson {lesson_id} not found for indexing")
            return

        # Get task title for context
        task_title = ""
        if lesson.task_id:
            task_result = await db.execute(
                select(Task.title).where(Task.id == lesson.task_id)
            )
            row = task_result.first()
            if row:
                task_title = row[0]

        text = f"Lesson from task: {task_title}\n\n{lesson.text}"

        metadata = {
            "doc_type": "lesson",
            "doc_id": lesson_id,
            "task_id": lesson.task_id or "",
            "project_id": lesson.project_id or "",
            "title": f"Lesson: {task_title[:80]}",
        }

        chunks = await index_document(f"lesson_{lesson_id}", text, metadata, user_id)
        logger.info(f"Indexed lesson {lesson_id}: {chunks} chunks")


@celery.task(name="worker.tasks.rag_tasks.delete_note_index")
def delete_note_index(note_id: str, user_id: str):
    """Remove a note's vectors from Pinecone."""
    try:
        run_async(_delete_note_index(note_id, user_id))
    except Exception as exc:
        logger.error(f"Failed to delete note index {note_id}: {exc}")


async def _delete_note_index(note_id: str, user_id: str):
    from services.rag_service import delete_document
    await delete_document(note_id, user_id)
    logger.info(f"Deleted index for note {note_id}")
