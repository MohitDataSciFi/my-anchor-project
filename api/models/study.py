"""
Anchor — Study Library Models
StudyTopic (self-referential 3-level hierarchy), StudyContent, StudySession, TopicTaskLink.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, ForeignKey, Text, Integer, Float, Boolean,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from models.enums import StudyTopicStatus, StudySessionMode, StudyContentBlockType


class StudyTopic(Base):
    __tablename__ = "study_topics"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    parent_topic_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("study_topics.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        comment="NULL for root topics; 3 levels max enforced at app layer",
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    icon: Mapped[str | None] = mapped_column(
        String(50), nullable=True, comment="Emoji or icon identifier"
    )
    color: Mapped[str | None] = mapped_column(
        String(20), nullable=True, comment="Hex color for card accent"
    )
    status: Mapped[str] = mapped_column(
        String(20),
        default=StudyTopicStatus.NOT_STARTED.value,
        nullable=False,
    )
    confidence: Mapped[int] = mapped_column(
        Integer, default=1, nullable=False,
        comment="Self-rated 1-5",
    )
    target_hours_per_week: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    needs_review: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        comment="Auto-set when topic untouched 14+ days",
    )
    last_studied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    parent = relationship(
        "StudyTopic", remote_side="StudyTopic.id", lazy="selectin"
    )
    children = relationship(
        "StudyTopic", back_populates="parent", lazy="selectin",
        foreign_keys="[StudyTopic.parent_topic_id]",
    )
    content_blocks = relationship(
        "StudyContent", back_populates="topic", lazy="selectin",
        cascade="all, delete-orphan",
    )
    sessions = relationship(
        "StudySession", back_populates="topic", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<StudyTopic {self.title}>"


class StudyContent(Base):
    __tablename__ = "study_content"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    topic_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("study_topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    block_type: Mapped[str] = mapped_column(
        String(20),
        default=StudyContentBlockType.CONCEPT.value,
        nullable=False,
        comment="concept | code | gotcha | question | resource",
    )
    title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    content_md: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    position: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="Ordering within topic",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    topic = relationship("StudyTopic", back_populates="content_blocks")

    def __repr__(self) -> str:
        return f"<StudyContent {self.block_type}: {self.title}>"


class StudySession(Base):
    __tablename__ = "study_sessions"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    topic_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("study_topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    ended_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    duration_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    mode: Mapped[str] = mapped_column(
        String(20),
        default=StudySessionMode.READING.value,
        nullable=False,
        comment="reading | watching | practicing | reviewing | project",
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    manual_entry: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False,
        comment="True if logged retroactively",
    )

    # Relationships
    topic = relationship("StudyTopic", back_populates="sessions")

    def __repr__(self) -> str:
        return f"<StudySession {self.topic_id} {self.mode}>"


class TopicTaskLink(Base):
    __tablename__ = "topic_task_links"

    topic_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("study_topics.id", ondelete="CASCADE"),
        primary_key=True,
    )
    task_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        primary_key=True,
    )
