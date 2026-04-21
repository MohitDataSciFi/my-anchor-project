"""
Anchor — Reading Queue Router
CRUD for reading items + "Walk me through it" AI flow.
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.reading_service import (
    add_reading_item,
    list_reading_items,
    get_reading_item,
    update_reading_item,
    start_reading,
    finish_reading,
    delete_reading_item,
    walk_me_through,
)

router = APIRouter(prefix="/reading", tags=["reading"])


# ── Schemas ──────────────────────────────────────────────────

class ReadingItemCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=1000)
    url: str | None = None
    source_type: str | None = None
    estimated_minutes: int | None = None


class ReadingItemUpdate(BaseModel):
    title: str | None = None
    url: str | None = None
    source_type: str | None = None
    estimated_minutes: int | None = None
    notes_md: str | None = None


class ReadingItemResponse(BaseModel):
    id: str
    user_id: str
    title: str
    url: str | None = None
    source_type: str | None = None
    status: str
    estimated_minutes: int | None = None
    actual_minutes: int | None = None
    notes_md: str | None = None
    summary_md: str | None = None
    added_at: str
    started_at: str | None = None
    finished_at: str | None = None

    class Config:
        from_attributes = True


class FinishRequest(BaseModel):
    notes_md: str | None = None
    actual_minutes: int | None = None


class WalkthroughRequest(BaseModel):
    paste_content: str | None = None


# ── Endpoints ────────────────────────────────────────────────

@router.post("", response_model=ReadingItemResponse, status_code=status.HTTP_201_CREATED)
async def add_reading_endpoint(
    body: ReadingItemCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add an item to the reading queue."""
    item = await add_reading_item(
        user.id, body.title, db,
        url=body.url,
        source_type=body.source_type,
        estimated_minutes=body.estimated_minutes,
    )
    return item


@router.get("", response_model=list[ReadingItemResponse])
async def list_reading_endpoint(
    status_filter: str | None = None,
    limit: int = Query(50, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    items = await list_reading_items(user.id, db, status_filter=status_filter, limit=limit)
    return [ReadingItemResponse.model_validate(i) for i in items]


@router.get("/{item_id}", response_model=ReadingItemResponse)
async def get_reading_endpoint(
    item_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item = await get_reading_item(item_id, user.id, db)
    if item is None:
        raise HTTPException(status_code=404, detail="Reading item not found")
    return item


@router.put("/{item_id}", response_model=ReadingItemResponse)
async def update_reading_endpoint(
    item_id: str,
    body: ReadingItemUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    item = await update_reading_item(
        item_id, user.id, db,
        **body.model_dump(exclude_none=True),
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Reading item not found")
    return item


@router.post("/{item_id}/start", response_model=ReadingItemResponse)
async def start_reading_endpoint(
    item_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a reading item as in-progress."""
    item = await start_reading(item_id, user.id, db)
    if item is None:
        raise HTTPException(status_code=404, detail="Reading item not found")
    return item


@router.post("/{item_id}/finish", response_model=ReadingItemResponse)
async def finish_reading_endpoint(
    item_id: str,
    body: FinishRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark a reading item as done."""
    item = await finish_reading(
        item_id, user.id, db,
        notes_md=body.notes_md if body else None,
        actual_minutes=body.actual_minutes if body else None,
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Reading item not found")
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_reading_endpoint(
    item_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if not await delete_reading_item(item_id, user.id, db):
        raise HTTPException(status_code=404, detail="Reading item not found")


@router.post("/{item_id}/walkthrough")
async def walkthrough_endpoint(
    item_id: str,
    body: WalkthroughRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """AI 'Walk me through it' — guided breakdown of a reading item."""
    content = await walk_me_through(
        item_id, user.id, db,
        paste_content=body.paste_content if body else None,
    )
    return {"walkthrough": content}
