"""
Anchor — Flashcards Router
SM-2 spaced repetition review, CRUD, auto-generation.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.flashcard_service import (
    get_due_cards,
    review_card,
    create_card,
    list_cards,
    delete_card,
    auto_generate_cards,
    get_flashcard_stats,
)

router = APIRouter(prefix="/flashcards", tags=["flashcards"])


# ── Schemas ──────────────────────────────────────────────────

class CardCreate(BaseModel):
    front: str = Field(..., min_length=1)
    back: str = Field(..., min_length=1)
    topic_id: str | None = None
    note_id: str | None = None


class ReviewSubmit(BaseModel):
    quality: int = Field(..., ge=0, le=5)


class GenerateRequest(BaseModel):
    content: str = Field(..., min_length=10)
    topic_id: str | None = None
    note_id: str | None = None


class CardResponse(BaseModel):
    id: str
    front: str
    back: str
    topic_id: str | None = None
    note_id: str | None = None
    ease: float
    interval_days: int
    next_review_at: str
    created_at: str

    class Config:
        from_attributes = True


# ── Endpoints ────────────────────────────────────────────────

@router.get("/due", response_model=list[CardResponse])
async def get_due_endpoint(
    topic_id: str | None = None,
    limit: int = Query(20, le=50),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get flashcards due for review."""
    cards = await get_due_cards(user.id, db, topic_id=topic_id, limit=limit)
    return [CardResponse.model_validate(c) for c in cards]


@router.post("/{card_id}/review", response_model=CardResponse)
async def review_endpoint(
    card_id: str,
    body: ReviewSubmit,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit a review (0=blackout, 5=perfect)."""
    card = await review_card(card_id, user.id, body.quality, db)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


@router.post("", response_model=CardResponse, status_code=status.HTTP_201_CREATED)
async def create_card_endpoint(
    body: CardCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a flashcard manually."""
    card = await create_card(
        db, body.front, body.back,
        topic_id=body.topic_id,
        note_id=body.note_id,
    )
    return card


@router.get("", response_model=list[CardResponse])
async def list_cards_endpoint(
    topic_id: str | None = None,
    limit: int = Query(50, le=200),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cards = await list_cards(user.id, db, topic_id=topic_id, limit=limit)
    return [CardResponse.model_validate(c) for c in cards]


@router.delete("/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_card_endpoint(
    card_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await delete_card(card_id, db):
        raise HTTPException(status_code=404, detail="Card not found")


@router.post("/generate", response_model=list[CardResponse])
async def generate_cards_endpoint(
    body: GenerateRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Auto-generate flashcards from pasted content."""
    cards = await auto_generate_cards(
        user.id, body.content, db,
        topic_id=body.topic_id,
        note_id=body.note_id,
    )
    return [CardResponse.model_validate(c) for c in cards]


@router.get("/stats")
async def flashcard_stats_endpoint(
    topic_id: str | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get flashcard statistics."""
    stats = await get_flashcard_stats(user.id, db, topic_id=topic_id)
    return stats
