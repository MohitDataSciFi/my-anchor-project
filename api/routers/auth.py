"""
Anchor — Auth Router
Magic link authentication endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.auth import (
    MagicLinkRequest, MagicLinkResponse,
    VerifyTokenRequest, TokenResponse, UserResponse,
)
from services.auth_service import request_magic_link, verify_magic_link

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/magic-link", response_model=MagicLinkResponse)
async def send_magic_link(
    body: MagicLinkRequest,
    db: AsyncSession = Depends(get_db),
):
    """Send a magic link to the provided email address."""
    result = await request_magic_link(body.email, db)
    return MagicLinkResponse(**result)


@router.post("/verify", response_model=TokenResponse)
async def verify_token(
    body: VerifyTokenRequest,
    db: AsyncSession = Depends(get_db),
):
    """Verify a magic link token and return a JWT."""
    result = await verify_magic_link(body.token, db)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired magic link",
        )
    return TokenResponse(**result)


@router.get("/me", response_model=UserResponse)
async def get_me(user: User = Depends(get_current_user)):
    """Get current authenticated user info."""
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        timezone=user.timezone,
        wip_limit=user.wip_limit,
        created_at=user.created_at.isoformat(),
    )
