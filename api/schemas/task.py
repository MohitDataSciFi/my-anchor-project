"""
Anchor — Pydantic Schemas: Task
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=1000)
    description: str | None = None
    outcome: str = Field(
        ..., min_length=1,
        description="Definition of Done — what does 'done' look like?",
    )
    project_id: str | None = None
    parent_task_id: str | None = None
    priority: int = 0
    energy_required: str | None = None
    deadline: datetime | None = None
    estimated_minutes: int | None = None
    tags: list[str] | None = None
    source_channel: str | None = "web"


class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    outcome: str | None = None
    status: str | None = None
    priority: int | None = None
    energy_required: str | None = None
    deadline: datetime | None = None
    estimated_minutes: int | None = None
    actual_minutes: int | None = None
    tags: list[str] | None = None
    project_id: str | None = None


class TaskCloseRequest(BaseModel):
    lesson: str = Field(
        ..., min_length=1,
        description="What did you learn? What would you do differently?",
    )
    skip_reason: str | None = Field(
        None,
        description="If skipping lesson (e.g., 'trivial task'), provide reason",
    )


class TaskResponse(BaseModel):
    id: str
    user_id: str
    project_id: str | None = None
    parent_task_id: str | None = None
    title: str
    description: str | None = None
    outcome: str
    status: str
    priority: int
    energy_required: str | None = None
    deadline: datetime | None = None
    estimated_minutes: int | None = None
    actual_minutes: int | None = None
    tags: list[str] | None = None
    source_channel: str | None = None
    clarified_at: datetime | None = None
    last_touched_at: datetime | None = None
    stale_at: datetime | None = None
    closed_at: datetime | None = None
    closed_reason: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
