"""
Anchor — Integration Model
OAuth tokens for external services (GitHub, Google, Slack, etc.).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from core.database import Base


class Integration(Base):
    __tablename__ = "integrations"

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
    provider: Mapped[str] = mapped_column(
        String(30), nullable=False,
        comment="github | jira | notion | google | slack",
    )
    access_token_enc: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Fernet-encrypted access token",
    )
    refresh_token_enc: Mapped[str | None] = mapped_column(
        Text, nullable=True,
        comment="Fernet-encrypted refresh token",
    )
    metadata_json: Mapped[dict | None] = mapped_column(
        JSONB, default=dict, nullable=True,
        comment="Provider-specific metadata (org, workspace, etc.)",
    )
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False,
    )
    expires_at: Mapped[datetime | None] = mapped_column(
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

    def __repr__(self) -> str:
        return f"<Integration {self.provider} for user {self.user_id[:8]}>"
