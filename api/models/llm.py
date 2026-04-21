"""
Anchor — LLM Models
LLMKey (key health tracking) and LLMCall (call audit log).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String, DateTime, Integer, Boolean, Float,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class LLMKey(Base):
    """
    Tracks health of each API key per LLM provider.
    key_hash = sha256(key)[:12] — raw keys are NEVER stored.
    """
    __tablename__ = "llm_keys"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True,
        comment="groq | deepseek | gemini | openai | anthropic",
    )
    key_hash: Mapped[str] = mapped_column(
        String(12), nullable=False, unique=True,
        comment="sha256(key)[:12] — never store raw keys",
    )
    status: Mapped[str] = mapped_column(
        String(10), default="active", nullable=False,
        comment="active | cooling | dead | capped",
    )
    cooling_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    tokens_today: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    errors_today: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<LLMKey {self.provider}:{self.key_hash} [{self.status}]>"


class LLMCall(Base):
    """
    Audit log for every LLM API call — for cost tracking and observability.
    """
    __tablename__ = "llm_calls"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
    )
    user_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True,
        comment="NULL for system-level calls (cron jobs)",
    )
    task_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True,
        comment="e.g., capture.classify, clarify.question",
    )
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False,
    )
    model: Mapped[str] = mapped_column(
        String(100), nullable=False,
    )
    key_hash: Mapped[str] = mapped_column(
        String(12), nullable=False,
        comment="sha256(key)[:12]",
    )
    tokens_in: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    tokens_out: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    latency_ms: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    success: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    error_code: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )
    estimated_cost_usd: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return f"<LLMCall {self.task_type} {self.provider}/{self.model}>"
