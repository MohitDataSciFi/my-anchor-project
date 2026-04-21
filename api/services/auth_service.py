"""
Anchor — Auth Service
Magic link authentication flow.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.security import (
    create_access_token,
    create_magic_link_token,
    create_magic_link_expiry,
)
from models.user import User

logger = logging.getLogger(__name__)
settings = get_settings()


async def request_magic_link(email: str, db: AsyncSession) -> dict:
    """Generate a magic link for the given email. Creates user if needed."""
    # Find or create user
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(email=email)
        db.add(user)
        await db.flush()
        logger.info(f"Created new user: {email}")

    # Generate magic link token
    token = create_magic_link_token()
    user.magic_link_token = token
    user.magic_link_expires_at = create_magic_link_expiry()
    await db.flush()

    magic_link = f"{settings.APP_URL}/auth/verify?token={token}"

    # In dev mode, log the link instead of sending email
    if settings.is_dev:
        logger.info(f"🔗 Magic link for {email}: {magic_link}")
        return {"message": "Magic link sent (check console in dev mode)", "magic_link": magic_link}

    # In production, send via Resend
    if settings.RESEND_API_KEY:
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                await client.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {settings.RESEND_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": f"Anchor <noreply@{settings.APP_URL.replace('https://', '').replace('http://', '')}>",
                        "to": [email],
                        "subject": "Sign in to Anchor",
                        "html": f'<p>Click to sign in:</p><a href="{magic_link}">Sign in to Anchor</a><p>Link expires in 15 minutes.</p>',
                    },
                )
        except Exception as e:
            logger.error(f"Failed to send magic link email: {e}")
            # Fall back to returning the link
            return {"message": "Magic link generated", "magic_link": magic_link}

    return {"message": "Magic link sent to your email"}


async def verify_magic_link(token: str, db: AsyncSession) -> dict | None:
    """Verify a magic link token and return JWT if valid."""
    result = await db.execute(
        select(User).where(User.magic_link_token == token)
    )
    user = result.scalar_one_or_none()

    if user is None:
        return None

    if user.magic_link_expires_at is None:
        return None

    if datetime.now(timezone.utc) > user.magic_link_expires_at:
        return None

    # Clear the magic link token (one-time use)
    user.magic_link_token = None
    user.magic_link_expires_at = None
    await db.flush()

    # Generate JWT
    access_token = create_access_token(user_id=user.id, email=user.email)

    return {
        "access_token": access_token,
        "token_type": "bearer",
    }
