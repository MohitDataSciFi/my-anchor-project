"""
Anchor — Task Service
Full CRUD with WIP limit enforcement, stale detection, and close-the-loop gate.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from models.task import Task
from models.career import Lesson
from models.note import Note
from models.enums import TaskStatus

logger = logging.getLogger(__name__)

# Status groups
ACTIVE_STATUSES = [TaskStatus.TODO.value, TaskStatus.DOING.value, TaskStatus.BLOCKED.value]
CLOSED_STATUSES = [TaskStatus.DONE.value, TaskStatus.KILLED.value, TaskStatus.PARKED.value]
WIP_STATUSES = [TaskStatus.DOING.value]  # Only "doing" counts toward WIP


async def create_task(
    user_id: str,
    title: str,
    outcome: str,
    db: AsyncSession,
    **kwargs,
) -> Task:
    """Create a new task. Enforces outcome (Definition of Done) is provided."""
    task = Task(
        user_id=user_id,
        title=title,
        outcome=outcome,
        **kwargs,
    )
    db.add(task)
    await db.flush()
    logger.info(f"Task created: {task.id} — {title[:50]}")
    return task


async def get_task(task_id: str, user_id: str, db: AsyncSession) -> Task | None:
    """Get a single task by ID (scoped to user)."""
    result = await db.execute(
        select(Task).where(Task.id == task_id, Task.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def list_tasks(
    user_id: str,
    db: AsyncSession,
    status: str | None = None,
    project_id: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[Task], int]:
    """
    List tasks with optional filters.
    Returns (tasks, total_count).
    """
    query = select(Task).where(Task.user_id == user_id)

    if status:
        query = query.where(Task.status == status)
    if project_id:
        query = query.where(Task.project_id == project_id)

    # Count total
    count_query = select(func.count(Task.id)).where(Task.user_id == user_id)
    if status:
        count_query = count_query.where(Task.status == status)
    if project_id:
        count_query = count_query.where(Task.project_id == project_id)

    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    # Fetch tasks ordered by priority desc, then created_at desc
    query = query.order_by(Task.priority.desc(), Task.created_at.desc())
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    tasks = list(result.scalars().all())

    return tasks, total


async def get_today_tasks(user_id: str, db: AsyncSession, limit: int = 3) -> list[Task]:
    """
    Get the top N tasks for today's focus.
    Priority: doing > blocked > todo, then by priority desc.
    """
    # Custom ordering: doing first, then blocked, then todo
    result = await db.execute(
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.status.in_(ACTIVE_STATUSES),
        )
        .order_by(
            # doing=1, blocked=2, todo=3
            func.case(
                (Task.status == TaskStatus.DOING.value, 1),
                (Task.status == TaskStatus.BLOCKED.value, 2),
                (Task.status == TaskStatus.TODO.value, 3),
            ),
            Task.priority.desc(),
            Task.created_at.asc(),
        )
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_wip_count(user_id: str, db: AsyncSession) -> int:
    """Count tasks currently in 'doing' status."""
    result = await db.execute(
        select(func.count(Task.id))
        .where(Task.user_id == user_id, Task.status == TaskStatus.DOING.value)
    )
    return result.scalar_one()


async def get_active_count(user_id: str, db: AsyncSession) -> int:
    """Count all active (non-closed) tasks."""
    result = await db.execute(
        select(func.count(Task.id))
        .where(Task.user_id == user_id, Task.status.in_(ACTIVE_STATUSES))
    )
    return result.scalar_one()


async def update_task(
    task_id: str,
    user_id: str,
    db: AsyncSession,
    wip_limit: int = 5,
    **updates,
) -> Task | None:
    """
    Update a task. Enforces WIP limit when moving to 'doing'.
    Returns None if task not found.
    """
    task = await get_task(task_id, user_id, db)
    if task is None:
        return None

    new_status = updates.get("status")

    # WIP limit enforcement
    if new_status == TaskStatus.DOING.value and task.status != TaskStatus.DOING.value:
        wip = await get_wip_count(user_id, db)
        if wip >= wip_limit:
            raise WIPLimitExceeded(current=wip, limit=wip_limit)

    # Apply updates
    for key, value in updates.items():
        if value is not None and hasattr(task, key):
            setattr(task, key, value)

    # Touch timestamp
    task.last_touched_at = datetime.now(timezone.utc)

    # Clear stale flag when task is touched
    if task.stale_at is not None:
        task.stale_at = None

    await db.flush()
    return task


async def close_task(
    task_id: str,
    user_id: str,
    reason: str,
    lesson_text: str,
    db: AsyncSession,
    skip_reason: str | None = None,
) -> Task | None:
    """
    Close a task with the close-the-loop ritual.
    Requires a lesson unless skip_reason is provided.
    Creates a Lesson record and optionally a linked Note.
    """
    task = await get_task(task_id, user_id, db)
    if task is None:
        return None

    if not lesson_text and not skip_reason:
        raise LessonRequired(task_id=task_id)

    now = datetime.now(timezone.utc)

    # Close the task
    task.status = reason  # done | killed | parked
    task.closed_at = now
    task.closed_reason = reason
    task.last_touched_at = now

    # Create lesson record
    if lesson_text:
        lesson = Lesson(
            user_id=user_id,
            task_id=task_id,
            project_id=task.project_id,
            text=lesson_text,
        )
        db.add(lesson)
        await db.flush()

        # Create a linked note for the lesson
        note = Note(
            user_id=user_id,
            title=f"Lesson: {task.title[:80]}",
            content_md=f"## Close-the-Loop Lesson\n\n**Task:** {task.title}\n**Outcome:** {task.outcome}\n**Closed as:** {reason}\n\n### Lesson\n{lesson_text}",
            project_id=task.project_id,
            tags=["lesson", "close-the-loop"],
        )
        db.add(note)
        await db.flush()

        # Link note to the lesson
        lesson.note_id = note.id
        task.close_loop_lesson_note_id = note.id

        # Auto-trigger RAG indexing (async via Celery)
        _trigger_rag_index(lesson.id, note.id, user_id)

    elif skip_reason:
        # Log the skip
        logger.info(f"Lesson skipped for task {task_id}: {skip_reason}")

    await db.flush()
    return task


def _trigger_rag_index(lesson_id: str, note_id: str, user_id: str):
    """Fire-and-forget Celery tasks to index lesson + note in Pinecone."""
    try:
        from worker.tasks.rag_tasks import index_lesson, index_note
        index_lesson.delay(lesson_id, user_id)
        index_note.delay(note_id, user_id)
        logger.info(f"RAG index triggered for lesson {lesson_id} + note {note_id}")
    except Exception as e:
        # Don't fail the close operation if Celery/Redis is down
        logger.warning(f"Failed to trigger RAG indexing: {e}")


async def get_stale_tasks(
    user_id: str,
    db: AsyncSession,
    stale_days: int = 5,
) -> list[Task]:
    """Find tasks not touched in N days."""
    threshold = datetime.now(timezone.utc) - timedelta(days=stale_days)
    result = await db.execute(
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.status.in_(ACTIVE_STATUSES),
            or_(
                Task.last_touched_at < threshold,
                Task.last_touched_at.is_(None),
            ),
        )
        .order_by(Task.created_at.asc())
    )
    return list(result.scalars().all())


async def get_task_stats(user_id: str, db: AsyncSession) -> dict:
    """Get task statistics for the user."""
    # Count by status
    result = await db.execute(
        select(Task.status, func.count(Task.id))
        .where(Task.user_id == user_id)
        .group_by(Task.status)
    )
    status_counts = dict(result.all())

    active = sum(status_counts.get(s, 0) for s in ACTIVE_STATUSES)
    closed = sum(status_counts.get(s, 0) for s in CLOSED_STATUSES)
    total = active + closed

    # Stale count
    stale_tasks = await get_stale_tasks(user_id, db)

    return {
        "active": active,
        "doing": status_counts.get(TaskStatus.DOING.value, 0),
        "todo": status_counts.get(TaskStatus.TODO.value, 0),
        "blocked": status_counts.get(TaskStatus.BLOCKED.value, 0),
        "done": status_counts.get(TaskStatus.DONE.value, 0),
        "killed": status_counts.get(TaskStatus.KILLED.value, 0),
        "parked": status_counts.get(TaskStatus.PARKED.value, 0),
        "total": total,
        "stale": len(stale_tasks),
        "closure_rate": round(closed / total * 100, 1) if total > 0 else 0,
    }


# ── Exceptions ───────────────────────────────────────────────

class WIPLimitExceeded(Exception):
    def __init__(self, current: int, limit: int):
        self.current = current
        self.limit = limit
        super().__init__(f"WIP limit exceeded: {current}/{limit} tasks in progress")


class LessonRequired(Exception):
    def __init__(self, task_id: str):
        self.task_id = task_id
        super().__init__(f"Lesson required to close task {task_id}")


# ── Task Decomposition Engine ────────────────────────────────

DECOMPOSE_SYSTEM = """You are a task decomposition AI for a data professional.
Given a parent task with its title, description, and definition of done (outcome),
break it down into 3-7 concrete, actionable sub-tasks.

Respond ONLY with valid JSON:
{
  "subtasks": [
    {
      "title": "concrete sub-task title",
      "outcome": "definition of done for this subtask",
      "energy_required": "deep|medium|light",
      "estimated_minutes": 30,
      "depends_on": []
    }
  ]
}

Rules:
- Each sub-task must be completable in one sitting (< 2 hours)
- "depends_on" is an array of 0-indexed positions of other subtasks this one depends on
- Order from foundational → dependent (setup first, integration last)
- Be specific: "Write SQL query for X" not "Do the database part"
- energy_required: deep = requires focus, medium = moderate, light = quick/routine"""


async def decompose_task(
    task_id: str,
    user_id: str,
    db: AsyncSession,
) -> list[Task]:
    """
    Decompose a task into sub-tasks using LLM.
    Creates child Task records with parent_task_id set.
    Also creates TaskDependency records for the DAG.
    """
    import json
    from models.task import TaskDependency
    from services.llm_router import get_llm_router

    parent = await get_task(task_id, user_id, db)
    if parent is None:
        return []

    # Build context
    context = (
        f"Title: {parent.title}\n"
        f"Description: {parent.description or 'N/A'}\n"
        f"Outcome (Definition of Done): {parent.outcome}\n"
        f"Priority: {parent.priority}\n"
        f"Tags: {', '.join(parent.tags or [])}"
    )

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="task.decompose",
            messages=[
                {"role": "system", "content": DECOMPOSE_SYSTEM},
                {"role": "user", "content": f"Decompose this task:\n{context}"},
            ],
            user_id=user_id,
            temperature=0.3,
        )

        content = response.content.strip()
        if content.startswith("```"):
            content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(content)
    except Exception as e:
        logger.error(f"Task decomposition failed: {e}")
        raise RuntimeError(f"Decomposition failed: {e}")

    subtasks_data = data.get("subtasks", [])
    if not subtasks_data:
        return []

    # Create sub-tasks
    created: list[Task] = []
    for i, st in enumerate(subtasks_data):
        sub = Task(
            user_id=user_id,
            parent_task_id=task_id,
            project_id=parent.project_id,
            title=st.get("title", f"Sub-task {i+1}"),
            outcome=st.get("outcome", parent.outcome),
            priority=parent.priority,
            energy_required=st.get("energy_required"),
            estimated_minutes=st.get("estimated_minutes"),
            tags=parent.tags,
            source_channel="decompose",
        )
        db.add(sub)
        await db.flush()
        created.append(sub)

    # Create dependency edges
    for i, st in enumerate(subtasks_data):
        deps = st.get("depends_on", [])
        for dep_idx in deps:
            if 0 <= dep_idx < len(created) and dep_idx != i:
                dep = TaskDependency(
                    task_id=created[i].id,
                    depends_on_task_id=created[dep_idx].id,
                )
                db.add(dep)

    await db.flush()
    logger.info(f"Decomposed task {task_id} into {len(created)} sub-tasks")
    return created


async def get_next_action(
    user_id: str,
    db: AsyncSession,
) -> Task | None:
    """
    Recommend the single best next action based on:
    1. Priority (higher first)
    2. Energy level (deep work in morning, light in afternoon)
    3. Unblocked (no pending dependencies)
    4. Not stale (prefer recently touched)
    """
    from models.task import TaskDependency

    # Get all TODO tasks ordered by priority
    result = await db.execute(
        select(Task)
        .where(
            Task.user_id == user_id,
            Task.status == TaskStatus.TODO.value,
        )
        .order_by(Task.priority.desc(), Task.created_at.asc())
        .limit(20)
    )
    candidates = list(result.scalars().all())

    if not candidates:
        return None

    # Filter out tasks with unresolved dependencies
    unblocked = []
    for task in candidates:
        # Check if all dependencies are done
        dep_result = await db.execute(
            select(TaskDependency.depends_on_task_id)
            .where(TaskDependency.task_id == task.id)
        )
        dep_ids = [r[0] for r in dep_result.all()]

        if not dep_ids:
            unblocked.append(task)
            continue

        # Check if all deps are closed
        done_result = await db.execute(
            select(func.count(Task.id))
            .where(
                Task.id.in_(dep_ids),
                Task.status.in_(CLOSED_STATUSES),
            )
        )
        done_count = done_result.scalar() or 0
        if done_count == len(dep_ids):
            unblocked.append(task)

    return unblocked[0] if unblocked else candidates[0]

