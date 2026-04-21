"""
Anchor — Study Library Router
CRUD for topics, content blocks, and study sessions with timer.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.study_service import (
    create_topic,
    get_topic,
    list_topics,
    update_topic,
    delete_topic,
    add_content_block,
    update_content_block,
    delete_content_block,
    start_session,
    stop_session,
    log_manual_session,
    list_sessions,
    compute_topic_progress,
)

router = APIRouter(prefix="/study", tags=["study"])


# ── Schemas ──────────────────────────────────────────────────

class TopicCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    parent_topic_id: str | None = None
    description: str | None = None
    icon: str | None = None
    color: str | None = None
    target_hours_per_week: float | None = None


class TopicUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    icon: str | None = None
    color: str | None = None
    status: str | None = None
    confidence: int | None = None
    target_hours_per_week: float | None = None


class TopicResponse(BaseModel):
    id: str
    user_id: str
    parent_topic_id: str | None = None
    title: str
    description: str | None = None
    icon: str | None = None
    color: str | None = None
    status: str
    confidence: int
    target_hours_per_week: float | None = None
    needs_review: bool
    last_studied_at: str | None = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class ContentBlockCreate(BaseModel):
    block_type: str = "concept"
    title: str | None = None
    content_md: str | None = None
    source_url: str | None = None


class ContentBlockUpdate(BaseModel):
    block_type: str | None = None
    title: str | None = None
    content_md: str | None = None
    source_url: str | None = None
    position: int | None = None


class ContentBlockResponse(BaseModel):
    id: str
    topic_id: str
    block_type: str
    title: str | None = None
    content_md: str | None = None
    source_url: str | None = None
    position: int
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


class SessionStart(BaseModel):
    topic_id: str
    mode: str = "reading"


class SessionStop(BaseModel):
    notes: str | None = None


class ManualSession(BaseModel):
    topic_id: str
    duration_minutes: int = Field(..., ge=1, le=720)
    mode: str = "reading"
    notes: str | None = None


class SessionResponse(BaseModel):
    id: str
    user_id: str
    topic_id: str
    started_at: str
    ended_at: str | None = None
    duration_minutes: int | None = None
    mode: str
    notes: str | None = None
    manual_entry: bool

    class Config:
        from_attributes = True


# ── Topic Endpoints ──────────────────────────────────────────

@router.post("/topics", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
async def create_topic_endpoint(
    body: TopicCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a study topic (root or child)."""
    try:
        topic = await create_topic(
            user.id, body.title, db,
            parent_topic_id=body.parent_topic_id,
            description=body.description,
            icon=body.icon,
            color=body.color,
            target_hours_per_week=body.target_hours_per_week,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return topic


@router.get("/topics", response_model=list[TopicResponse])
async def list_topics_endpoint(
    parent_id: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List study topics. Returns root topics by default."""
    topics = await list_topics(user.id, db, parent_id=parent_id, root_only=(parent_id is None))
    return [TopicResponse.model_validate(t) for t in topics]


@router.get("/topics/{topic_id}", response_model=TopicResponse)
async def get_topic_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    topic = await get_topic(topic_id, user.id, db)
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    return topic


@router.get("/topics/{topic_id}/progress")
async def get_progress_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get recursive progress for a topic and its children."""
    progress = await compute_topic_progress(topic_id, user.id, db)
    if not progress:
        raise HTTPException(status_code=404, detail="Topic not found")
    return progress


@router.put("/topics/{topic_id}", response_model=TopicResponse)
async def update_topic_endpoint(
    topic_id: str,
    body: TopicUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    topic = await update_topic(
        topic_id, user.id, db,
        **body.model_dump(exclude_none=True),
    )
    if topic is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    return topic


@router.delete("/topics/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_topic_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await delete_topic(topic_id, user.id, db):
        raise HTTPException(status_code=404, detail="Topic not found")


# ── Content Block Endpoints ──────────────────────────────────

@router.post("/topics/{topic_id}/content", response_model=ContentBlockResponse, status_code=status.HTTP_201_CREATED)
async def add_content_endpoint(
    topic_id: str,
    body: ContentBlockCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        block = await add_content_block(
            topic_id, user.id, db,
            block_type=body.block_type,
            title=body.title,
            content_md=body.content_md,
            source_url=body.source_url,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return block


@router.put("/content/{block_id}", response_model=ContentBlockResponse)
async def update_content_endpoint(
    block_id: str,
    body: ContentBlockUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    block = await update_content_block(
        block_id, user.id, db,
        **body.model_dump(exclude_none=True),
    )
    if block is None:
        raise HTTPException(status_code=404, detail="Content block not found")
    return block


@router.delete("/content/{block_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_content_endpoint(
    block_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await delete_content_block(block_id, user.id, db):
        raise HTTPException(status_code=404, detail="Content block not found")


# ── Session Endpoints ────────────────────────────────────────

@router.post("/sessions/start", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def start_session_endpoint(
    body: SessionStart,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Start a live study session timer."""
    try:
        session = await start_session(user.id, body.topic_id, db, mode=body.mode)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return session


@router.post("/sessions/{session_id}/stop", response_model=SessionResponse)
async def stop_session_endpoint(
    session_id: str,
    body: SessionStop | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Stop a running study session."""
    session = await stop_session(
        session_id, user.id, db,
        notes=body.notes if body else None,
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.post("/sessions/manual", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
async def manual_session_endpoint(
    body: ManualSession,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Log a retroactive study session."""
    try:
        session = await log_manual_session(
            user.id, body.topic_id, body.duration_minutes, db,
            mode=body.mode, notes=body.notes,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return session


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions_endpoint(
    topic_id: str | None = None,
    limit: int = Query(20, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sessions = await list_sessions(user.id, db, topic_id=topic_id, limit=limit)
    return [SessionResponse.model_validate(s) for s in sessions]


# ── Study AI Mode Endpoints ──────────────────────────────────

class TeachRequest(BaseModel):
    focus_area: str | None = None


@router.post("/topics/{topic_id}/ai/quiz")
async def quiz_me_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI quiz — Socratic questions based on topic content."""
    from services.study_ai_service import quiz_me
    result = await quiz_me(topic_id, user.id, db)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result


@router.post("/topics/{topic_id}/ai/teach")
async def teach_me_endpoint(
    topic_id: str,
    body: TeachRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI teaches the topic using your own notes."""
    from services.study_ai_service import teach_me
    result = await teach_me(
        topic_id, user.id, db,
        focus_area=body.focus_area if body else None,
    )
    return {"content": result}


@router.post("/topics/{topic_id}/ai/expand")
async def expand_topic_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI suggests sub-topics for comprehensive coverage."""
    from services.study_ai_service import expand_topic
    result = await expand_topic(topic_id, user.id, db)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result


@router.post("/topics/{topic_id}/ai/summarize")
async def summarize_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI generates a 1-page cheat sheet from topic content."""
    from services.study_ai_service import summarize_topic
    result = await summarize_topic(topic_id, user.id, db)
    return {"cheat_sheet": result}


@router.post("/topics/{topic_id}/ai/practice")
async def practice_tasks_endpoint(
    topic_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI generates hands-on practice tasks."""
    from services.study_ai_service import generate_practice_tasks
    result = await generate_practice_tasks(topic_id, user.id, db)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result

