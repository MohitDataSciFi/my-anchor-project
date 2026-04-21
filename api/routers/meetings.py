"""
Anchor — Meeting & Tools Router
Meeting CRUD, action-item extraction, status reports, error analysis.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.meeting_service import (
    create_meeting,
    list_meetings,
    get_meeting,
    extract_action_items,
    generate_status_report,
    analyze_error,
)

router = APIRouter(prefix="/meetings", tags=["meetings"])


# ── Schemas ──────────────────────────────────────────────────

class MeetingCreate(BaseModel):
    title: str
    notes_md: str | None = None
    starts_at: str | None = None
    ends_at: str | None = None
    attendees: list[str] | None = None


class MeetingResponse(BaseModel):
    id: str
    user_id: str
    title: str
    source: str
    starts_at: str | None = None
    ends_at: str | None = None
    attendees: list[str] | None = None
    summary_md: str | None = None
    notes_md: str | None = None
    created_at: str

    class Config:
        from_attributes = True


class TranscriptInput(BaseModel):
    transcript: str | None = None


class ErrorInput(BaseModel):
    error_text: str


# ── Meeting CRUD ─────────────────────────────────────────────

@router.post("", response_model=MeetingResponse, status_code=status.HTTP_201_CREATED)
async def create_meeting_endpoint(
    body: MeetingCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a meeting record."""
    meeting = await create_meeting(
        user.id, body.title, db,
        notes_md=body.notes_md,
        starts_at=body.starts_at,
        ends_at=body.ends_at,
        attendees=body.attendees,
    )
    return meeting


@router.get("", response_model=list[MeetingResponse])
async def list_meetings_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    meetings = await list_meetings(user.id, db)
    return [MeetingResponse.model_validate(m) for m in meetings]


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting_endpoint(
    meeting_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    meeting = await get_meeting(meeting_id, user.id, db)
    if meeting is None:
        raise HTTPException(status_code=404, detail="Meeting not found")
    return meeting


# ── Action Item Extraction ───────────────────────────────────

@router.post("/{meeting_id}/extract")
async def extract_action_items_endpoint(
    meeting_id: str,
    body: TranscriptInput | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Extract action items from a meeting transcript or notes.
    Pass transcript in body, or uses existing meeting notes.
    """
    result = await extract_action_items(
        meeting_id, user.id, db,
        transcript=body.transcript if body else None,
    )
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ── Weekly Status Report ─────────────────────────────────────

@router.post("/tools/status-report")
async def status_report_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a weekly status report from task activity."""
    report = await generate_status_report(user.id, db)
    return {"report": report}


# ── Error Log Analyzer ───────────────────────────────────────

@router.post("/tools/analyze-error")
async def analyze_error_endpoint(
    body: ErrorInput,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Paste an error trace → get diagnosis + past lessons."""
    analysis = await analyze_error(user.id, body.error_text, db)
    return {"analysis": analysis}
