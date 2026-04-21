"""
Anchor — Application Configuration
Reads all settings from environment variables with sensible defaults.
"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Central configuration loaded from .env / environment variables."""

    # ── App ──────────────────────────────────────────────────
    APP_NAME: str = "Anchor"
    APP_URL: str = "http://localhost:3000"
    API_URL: str = "http://localhost:8000"
    ENVIRONMENT: str = "development"

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://anchor:anchor@localhost:5432/anchor"
    DATABASE_URL_SYNC: str = "postgresql://anchor:anchor@localhost:5432/anchor"

    # ── Redis ────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Auth ─────────────────────────────────────────────────
    JWT_SECRET: str = "change-me-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 72
    MAGIC_LINK_EXPIRATION_MINUTES: int = 15
    ENCRYPTION_KEY: str = ""  # Fernet key for OAuth token encryption

    # ── LLM Providers (comma-separated for key rotation) ────
    GROQ_API_KEYS: str = ""
    DEEPSEEK_API_KEYS: str = ""
    GEMINI_API_KEYS: str = ""
    PINECONE_API_KEYS: str = ""
    PINECONE_ENV: str = "us-east-1"
    OPENAI_API_KEYS: str = ""
    ANTHROPIC_API_KEYS: str = ""

    # ── Daily Token Caps (optional) ─────────────────────────
    GROQ_DAILY_TOKEN_CAP: Optional[int] = None
    DEEPSEEK_DAILY_TOKEN_CAP: Optional[int] = None
    GEMINI_DAILY_TOKEN_CAP: Optional[int] = None

    # ── Notifications ────────────────────────────────────────
    TELEGRAM_BOT_TOKEN: str = ""
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = ""
    RESEND_API_KEY: str = ""

    # ── Integrations (OAuth) ─────────────────────────────────
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    SLACK_CLIENT_ID: str = ""
    SLACK_CLIENT_SECRET: str = ""
    SLACK_SIGNING_SECRET: str = ""
    NOTION_CLIENT_ID: str = ""
    NOTION_CLIENT_SECRET: str = ""
    JIRA_CLIENT_ID: str = ""
    JIRA_CLIENT_SECRET: str = ""

    # ── Object Storage (R2) ──────────────────────────────────
    R2_ACCESS_KEY_ID: str = ""
    R2_SECRET_ACCESS_KEY: str = ""
    R2_BUCKET: str = "anchor-files"
    R2_ENDPOINT: str = ""

    # ── Observability ────────────────────────────────────────
    SENTRY_DSN: str = ""
    POSTHOG_API_KEY: str = ""

    # ── Helpers ──────────────────────────────────────────────
    def get_keys(self, provider: str) -> list[str]:
        """Parse comma-separated keys for a provider into a list."""
        raw = getattr(self, f"{provider.upper()}_API_KEYS", "")
        if not raw:
            return []
        return [k.strip() for k in raw.split(",") if k.strip()]

    def get_daily_cap(self, provider: str) -> Optional[int]:
        """Get optional daily token cap for a provider."""
        return getattr(self, f"{provider.upper()}_DAILY_TOKEN_CAP", None)

    @property
    def is_dev(self) -> bool:
        return self.ENVIRONMENT == "development"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
