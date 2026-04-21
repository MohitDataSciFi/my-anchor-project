"""
Anchor — Clarifier Router
Conversational clarification endpoints for turning raw captures into tasks.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.clarifier_agent import start_clarification, continue_clarification


router = APIRouter(prefix="/clarifier", tags=["clarifier"])


class ClarifyStartRequest(BaseModel):
    raw_text: str
    classification: dict | None = None


class ClarifyRespondRequest(BaseModel):
    user_response: str
    conversation_history: list[dict]


class ClarifyResponse(BaseModel):
    ai_message: str
    extraction: dict | None = None
    is_complete: bool
    conversation_history: list[dict]


@router.post("/start", response_model=ClarifyResponse)
async def start_clarify(
    body: ClarifyStartRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Start a clarification conversation for a raw capture.
    The AI will ask questions to extract a clear task definition.
    """
    result = await start_clarification(
        raw_text=body.raw_text,
        classification=body.classification,
        user_id=user.id,
    )
    return ClarifyResponse(**result)


@router.post("/respond", response_model=ClarifyResponse)
async def respond_to_clarifier(
    body: ClarifyRespondRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Continue the clarification conversation with the user's response.
    When is_complete=true, the extraction field contains structured task data.
    """
    result = await continue_clarification(
        conversation_history=body.conversation_history,
        user_response=body.user_response,
        user_id=user.id,
    )
    return ClarifyResponse(**result)
