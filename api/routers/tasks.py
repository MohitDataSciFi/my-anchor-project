"""
Anchor — Task Router
Full CRUD, today's top 3, stats, and close-the-loop.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.task import TaskCreate, TaskUpdate, TaskCloseRequest, TaskResponse
from services.task_service import (
    create_task,
    get_task,
    list_tasks,
    get_today_tasks,
    get_task_stats,
    update_task,
    close_task,
    get_wip_count,
    decompose_task,
    get_next_action,
    WIPLimitExceeded,
    LessonRequired,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task_endpoint(
    body: TaskCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a task. Outcome (Definition of Done) is mandatory."""
    task = await create_task(
        user_id=user.id,
        title=body.title,
        outcome=body.outcome,
        db=db,
        description=body.description,
        project_id=body.project_id,
        parent_task_id=body.parent_task_id,
        priority=body.priority,
        energy_required=body.energy_required,
        deadline=body.deadline,
        estimated_minutes=body.estimated_minutes,
        tags=body.tags,
        source_channel=body.source_channel,
    )
    return task


@router.get("", response_model=dict)
async def list_tasks_endpoint(
    status_filter: str | None = Query(None, alias="status"),
    project_id: str | None = None,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List tasks with optional status and project filters."""
    tasks, total = await list_tasks(
        user.id, db, status=status_filter,
        project_id=project_id, limit=limit, offset=offset,
    )
    return {
        "items": [TaskResponse.model_validate(t) for t in tasks],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/today")
async def get_today_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get today's top 3 focus tasks + WIP count + stats."""
    tasks = await get_today_tasks(user.id, db, limit=3)
    wip = await get_wip_count(user.id, db)
    stats = await get_task_stats(user.id, db)

    return {
        "top_tasks": [TaskResponse.model_validate(t) for t in tasks],
        "wip_count": wip,
        "wip_limit": user.wip_limit,
        "stats": stats,
    }


@router.get("/stats")
async def get_stats_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get task statistics."""
    return await get_task_stats(user.id, db)


@router.get("/next-action", response_model=TaskResponse | None)
async def next_action_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI-recommended next best action based on priority, energy, and dependencies."""
    task = await get_next_action(user.id, db)
    if task is None:
        return None
    return task


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task_endpoint(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a single task by ID."""
    task = await get_task(task_id, user.id, db)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/{task_id}/context")
async def get_context_pack_endpoint(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get an AI-generated context pack for a task — surfaces related notes, lessons, and suggested approach."""
    from services.digest_service import get_context_pack

    context = await get_context_pack(task_id, user.id, db)
    if not context:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task_id": task_id, "context_pack": context}


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task_endpoint(
    task_id: str,
    body: TaskUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update a task. Enforces WIP limit when moving to 'doing'."""
    try:
        task = await update_task(
            task_id, user.id, db,
            wip_limit=user.wip_limit,
            **body.model_dump(exclude_none=True),
        )
    except WIPLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "wip_limit_exceeded",
                "message": str(e),
                "current": e.current,
                "limit": e.limit,
            },
        )

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/close", response_model=TaskResponse)
async def close_task_endpoint(
    task_id: str,
    body: TaskCloseRequest,
    reason: str = Query("done", regex="^(done|killed|parked)$"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Close a task with the close-the-loop ritual.
    Requires a lesson (what did you learn?).
    Creates a Lesson record + linked Note.
    """
    try:
        task = await close_task(
            task_id, user.id, reason,
            lesson_text=body.lesson,
            skip_reason=body.skip_reason,
            db=db,
        )
    except LessonRequired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "lesson_required",
                "message": "Please share what you learned before closing this task.",
                "prompt": "What went well? What would you do differently next time?",
            },
        )

    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/{task_id}/decompose", response_model=list[TaskResponse])
async def decompose_task_endpoint(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    AI-powered task decomposition.
    Breaks an epic/large task into 3-7 actionable sub-tasks with DAG dependencies.
    """
    try:
        subtasks = await decompose_task(task_id, user.id, db)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))

    if not subtasks:
        raise HTTPException(status_code=404, detail="Task not found or no subtasks generated")
    return [TaskResponse.model_validate(t) for t in subtasks]


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task_endpoint(
    task_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete a task (hard delete — use close for soft close)."""
    task = await get_task(task_id, user.id, db)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.delete(task)
    await db.flush()
