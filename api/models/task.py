"""
Anchor — Task & Task Dependency Models
Core task model with outcome NOT NULL (Definition of Done enforced at DB level).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, ForeignKey, Text, Integer,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import Base
from models.enums import TaskStatus, EnergyLevel


class Task(Base):
    __tablename__ = "tasks"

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
    project_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    parent_task_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("tasks.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    title: Mapped[str] = mapped_column(String(1000), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Definition of Done — NOT NULL enforced
    outcome: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Definition of Done — what does 'done' look like?",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default=TaskStatus.TODO.value,
        nullable=False,
        index=True,
    )
    priority: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False,
        comment="Higher = more important",
    )
    energy_required: Mapped[str | None] = mapped_column(
        String(10), nullable=True,
        comment="deep | medium | light",
    )
    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    estimated_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    actual_minutes: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    tags: Mapped[list | None] = mapped_column(
        ARRAY(String), default=list, nullable=True
    )
    source_channel: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="web | telegram | whatsapp | email | slack",
    )
    source_external_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    clarified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_touched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    stale_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="When this task was flagged as stale",
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_reason: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="done | killed | parked",
    )
    close_loop_lesson_note_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("notes.id", ondelete="SET NULL", use_alter=True),
        nullable=True,
        comment="Linked note from close-the-loop ritual",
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
    user = relationship("User", back_populates="tasks")
    project = relationship("Project", back_populates="tasks")
    parent_task = relationship("Task", remote_side="Task.id", lazy="selectin")
    sub_tasks = relationship(
        "Task",
        back_populates="parent_task",
        lazy="selectin",
        foreign_keys="[Task.parent_task_id]",
    )

    def __repr__(self) -> str:
        return f"<Task {self.title[:50]}>"


class TaskDependency(Base):
    __tablename__ = "task_dependencies"

    task_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        primary_key=True,
    )
    depends_on_task_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        ForeignKey("tasks.id", ondelete="CASCADE"),
        primary_key=True,
    )

    __table_args__ = (
        CheckConstraint(
            "task_id != depends_on_task_id",
            name="no_self_dependency",
        ),
    )
