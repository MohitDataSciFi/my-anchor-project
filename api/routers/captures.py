"""
Anchor — Capture Router
Endpoints for creating captures (quick-add) and viewing the inbox.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from schemas.capture import CaptureCreate, CaptureResponse, CaptureListResponse
from services.capture_service import (
    create_capture,
    get_unclarified_captures,
    get_unclarified_count,
)

router = APIRouter(prefix="/captures", tags=["captures"])


@router.post("", response_model=CaptureResponse)
async def quick_capture(
    body: CaptureCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Quick-capture endpoint — dump anything.
    Auto-classifies via LLM and returns the classification.
    """
    result = await create_capture(
        user_id=user.id,
        raw_text=body.raw_text,
        channel=body.channel,
        media_url=body.media_url,
        db=db,
    )

    capture = result["capture"]
    classification = result["classification"]

    return CaptureResponse(
        id=capture.id,
        user_id=capture.user_id,
        raw_text=capture.raw_text,
        channel=capture.channel,
        media_url=capture.media_url,
        resolved_entity_type=capture.resolved_entity_type,
        resolved_entity_id=capture.resolved_entity_id,
        clarified=capture.clarified,
        classification=classification,
        created_at=capture.created_at,
    )


@router.get("/inbox", response_model=CaptureListResponse)
async def get_inbox(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all unclarified captures (the inbox)."""
    captures = await get_unclarified_captures(user.id, db)
    count = await get_unclarified_count(user.id, db)

    return CaptureListResponse(
        items=[
            CaptureResponse(
                id=c.id,
                user_id=c.user_id,
                raw_text=c.raw_text,
                channel=c.channel,
                media_url=c.media_url,
                resolved_entity_type=c.resolved_entity_type,
                resolved_entity_id=c.resolved_entity_id,
                clarified=c.clarified,
                classification=None,
                created_at=c.created_at,
            )
            for c in captures
        ],
        total=len(captures),
        unclarified_count=count,
    )
