"""
Anchor — Pydantic Schemas: Auth
"""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class MagicLinkRequest(BaseModel):
    email: EmailStr


class MagicLinkResponse(BaseModel):
    message: str = "Magic link sent"
    # In dev mode, we also return the link for convenience
    magic_link: str | None = None


class VerifyTokenRequest(BaseModel):
    token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    name: str | None = None
    timezone: str
    wip_limit: int
    created_at: str

    class Config:
        from_attributes = True
