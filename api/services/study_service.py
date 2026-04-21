"""
Anchor — Study Service
CRUD for topics/sub-topics/content, timer management, and progress computation.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select, func, update
from sqlalchemy.ext.asyncio import AsyncSession

from models.study import StudyTopic, StudyContent, StudySession
from models.enums import StudyTopicStatus

logger = logging.getLogger(__name__)


# ── Topic CRUD ───────────────────────────────────────────────

async def create_topic(
    user_id: str,
    title: str,
    db: AsyncSession,
    parent_topic_id: str | None = None,
    description: str | None = None,
    icon: str | None = None,
    color: str | None = None,
    target_hours_per_week: float | None = None,
) -> StudyTopic:
    """Create a study topic (root or child)."""
    # Enforce 3-level max depth
    if parent_topic_id:
        depth = await _get_depth(parent_topic_id, db)
        if depth >= 2:
            raise ValueError("Maximum topic nesting depth is 3 levels")

    topic = StudyTopic(
        user_id=user_id,
        parent_topic_id=parent_topic_id,
        title=title,
        description=description,
        icon=icon,
        color=color,
        target_hours_per_week=target_hours_per_week,
    )
    db.add(topic)
    await db.flush()
    logger.info(f"Study topic created: {topic.id} — {title}")
    return topic


async def _get_depth(topic_id: str, db: AsyncSession) -> int:
    """Get the nesting depth of a topic (0 = root)."""
    depth = 0
    current_id = topic_id
    while current_id:
        result = await db.execute(
            select(StudyTopic.parent_topic_id)
            .where(StudyTopic.id == current_id)
        )
        parent = result.scalar_one_or_none()
        if parent is None:
            break
        current_id = parent
        depth += 1
        if depth > 3:
            break
    return depth


async def get_topic(
    topic_id: str, user_id: str, db: AsyncSession
) -> StudyTopic | None:
    result = await db.execute(
        select(StudyTopic).where(
            StudyTopic.id == topic_id,
            StudyTopic.user_id == user_id,
        )
    )
    return result.scalar_one_or_none()


async def list_topics(
    user_id: str,
    db: AsyncSession,
    parent_id: str | None = None,
    root_only: bool = False,
) -> list[StudyTopic]:
    """List topics — root-only by default, or children of a parent."""
    query = select(StudyTopic).where(StudyTopic.user_id == user_id)
    if root_only or parent_id is None:
        query = query.where(StudyTopic.parent_topic_id.is_(None))
    else:
        query = query.where(StudyTopic.parent_topic_id == parent_id)

    query = query.order_by(StudyTopic.created_at.asc())
    result = await db.execute(query)
    return list(result.scalars().all())


async def update_topic(
    topic_id: str, user_id: str, db: AsyncSession, **kwargs
) -> StudyTopic | None:
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        return None
    for k, v in kwargs.items():
        if hasattr(topic, k):
            setattr(topic, k, v)
    await db.flush()
    return topic


async def delete_topic(
    topic_id: str, user_id: str, db: AsyncSession
) -> bool:
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        return False
    await db.delete(topic)
    await db.flush()
    return True


# ── Content Block CRUD ───────────────────────────────────────

async def add_content_block(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
    block_type: str = "concept",
    title: str | None = None,
    content_md: str | None = None,
    source_url: str | None = None,
) -> StudyContent:
    """Add a content block to a topic."""
    # Verify topic ownership
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        raise ValueError("Topic not found")

    # Get next position
    result = await db.execute(
        select(func.max(StudyContent.position))
        .where(StudyContent.topic_id == topic_id)
    )
    max_pos = result.scalar() or 0

    block = StudyContent(
        topic_id=topic_id,
        block_type=block_type,
        title=title,
        content_md=content_md,
        source_url=source_url,
        position=max_pos + 1,
    )
    db.add(block)
    await db.flush()
    return block


async def update_content_block(
    block_id: str, user_id: str, db: AsyncSession, **kwargs
) -> StudyContent | None:
    result = await db.execute(
        select(StudyContent)
        .join(StudyTopic, StudyContent.topic_id == StudyTopic.id)
        .where(StudyContent.id == block_id, StudyTopic.user_id == user_id)
    )
    block = result.scalar_one_or_none()
    if block is None:
        return None
    for k, v in kwargs.items():
        if hasattr(block, k):
            setattr(block, k, v)
    await db.flush()
    return block


async def delete_content_block(
    block_id: str, user_id: str, db: AsyncSession
) -> bool:
    result = await db.execute(
        select(StudyContent)
        .join(StudyTopic, StudyContent.topic_id == StudyTopic.id)
        .where(StudyContent.id == block_id, StudyTopic.user_id == user_id)
    )
    block = result.scalar_one_or_none()
    if block is None:
        return False
    await db.delete(block)
    await db.flush()
    return True


# ── Study Sessions ───────────────────────────────────────────

async def start_session(
    user_id: str,
    topic_id: str,
    db: AsyncSession,
    mode: str = "reading",
) -> StudySession:
    """Start a live study session."""
    # Verify topic ownership
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        raise ValueError("Topic not found")

    session = StudySession(
        user_id=user_id,
        topic_id=topic_id,
        mode=mode,
        started_at=datetime.now(timezone.utc),
    )
    db.add(session)
    await db.flush()

    # Update topic last_studied_at
    topic.last_studied_at = datetime.now(timezone.utc)
    if topic.status == StudyTopicStatus.NOT_STARTED.value:
        topic.status = StudyTopicStatus.IN_PROGRESS.value
    await db.flush()

    logger.info(f"Study session started: {session.id} on {topic.title}")
    return session


async def stop_session(
    session_id: str,
    user_id: str,
    db: AsyncSession,
    notes: str | None = None,
) -> StudySession | None:
    """Stop a study session and compute duration."""
    result = await db.execute(
        select(StudySession).where(
            StudySession.id == session_id,
            StudySession.user_id == user_id,
        )
    )
    session = result.scalar_one_or_none()
    if session is None:
        return None

    now = datetime.now(timezone.utc)
    session.ended_at = now
    session.duration_minutes = int(
        (now - session.started_at).total_seconds() / 60
    )
    if notes:
        session.notes = notes

    await db.flush()
    logger.info(f"Study session stopped: {session.id}, {session.duration_minutes}min")
    return session


async def log_manual_session(
    user_id: str,
    topic_id: str,
    duration_minutes: int,
    db: AsyncSession,
    mode: str = "reading",
    notes: str | None = None,
) -> StudySession:
    """Log a retroactive study session."""
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        raise ValueError("Topic not found")

    now = datetime.now(timezone.utc)
    session = StudySession(
        user_id=user_id,
        topic_id=topic_id,
        mode=mode,
        started_at=now,
        ended_at=now,
        duration_minutes=duration_minutes,
        notes=notes,
        manual_entry=True,
    )
    db.add(session)

    topic.last_studied_at = now
    await db.flush()
    return session


async def list_sessions(
    user_id: str,
    db: AsyncSession,
    topic_id: str | None = None,
    limit: int = 20,
) -> list[StudySession]:
    query = select(StudySession).where(StudySession.user_id == user_id)
    if topic_id:
        query = query.where(StudySession.topic_id == topic_id)
    query = query.order_by(StudySession.started_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


# ── Progress Computation ─────────────────────────────────────

async def compute_topic_progress(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
) -> dict:
    """
    Compute progress for a topic:
    - Total study hours
    - Session count
    - Confidence (self-rated or avg of children)
    - Child progress (recursive)
    """
    topic = await get_topic(topic_id, user_id, db)
    if topic is None:
        return {}

    # Total study time for this topic
    result = await db.execute(
        select(
            func.sum(StudySession.duration_minutes),
            func.count(StudySession.id),
        ).where(
            StudySession.topic_id == topic_id,
            StudySession.user_id == user_id,
        )
    )
    row = result.one()
    total_minutes = row[0] or 0
    session_count = row[1] or 0

    # Children confidence (avg)
    children = await list_topics(user_id, db, parent_id=topic_id)
    child_progress = []
    avg_confidence = topic.confidence

    if children:
        child_confidences = []
        for child in children:
            cp = await compute_topic_progress(child.id, user_id, db)
            child_progress.append(cp)
            child_confidences.append(cp.get("confidence", 1))
        if child_confidences:
            avg_confidence = round(
                sum(child_confidences) / len(child_confidences), 1
            )

    return {
        "topic_id": topic.id,
        "title": topic.title,
        "status": topic.status,
        "confidence": avg_confidence,
        "total_hours": round(total_minutes / 60, 1),
        "session_count": session_count,
        "last_studied_at": str(topic.last_studied_at) if topic.last_studied_at else None,
        "needs_review": topic.needs_review,
        "children": child_progress,
    }
