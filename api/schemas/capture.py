"""
Anchor — Capture Pydantic Schemas
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, Field


class CaptureCreate(BaseModel):
    raw_text: str = Field(..., min_length=1, max_length=10000)
    channel: str = "web"
    media_url: str | None = None


class CaptureClassification(BaseModel):
    """LLM-generated classification of a raw capture."""
    entity_type: str = Field(..., description="task | note | idea | question | bug | meeting | reading")
    title: str = Field(..., description="Cleaned-up title")
    suggested_project: str | None = None
    suggested_tags: list[str] = []
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    needs_clarification: bool = True
    clarification_questions: list[str] = []


class CaptureResponse(BaseModel):
    id: str
    user_id: str
    raw_text: str | None = None
    channel: str | None = None
    media_url: str | None = None
    resolved_entity_type: str | None = None
    resolved_entity_id: str | None = None
    clarified: bool
    classification: CaptureClassification | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class CaptureListResponse(BaseModel):
    items: list[CaptureResponse]
    total: int
    unclarified_count: int
