"""
Anchor — Capture Model
Raw captures from any channel before clarification.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Capture(Base):
    __tablename__ = "captures"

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
    raw_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    channel: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="web | telegram | whatsapp | email | slack",
    )
    media_url: Mapped[str | None] = mapped_column(
        String(2000), nullable=True,
        comment="URL to voice recording or attachment in R2",
    )
    resolved_entity_type: Mapped[str | None] = mapped_column(
        String(20), nullable=True,
        comment="task | idea | question | bug | etc.",
    )
    resolved_entity_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), nullable=True,
        comment="ID of the created task/note/etc.",
    )
    clarified: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<Capture {self.channel}: {(self.raw_text or '')[:40]}>"
