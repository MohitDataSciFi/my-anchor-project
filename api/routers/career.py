"""
Anchor — Career & Focus Analytics Router
Brag doc, monthly review, interview prep, focus analytics.
"""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.career_service import (
    generate_brag_doc,
    generate_monthly_review,
    quarterly_interview_prep,
    get_focus_analytics,
)

router = APIRouter(prefix="/career", tags=["career"])


@router.get("/brag-doc")
async def brag_doc_endpoint(
    months: int = Query(6, ge=1, le=12),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate an auto-built brag doc from your accomplishments."""
    doc = await generate_brag_doc(user.id, db, months=months)
    return {"brag_doc": doc, "period_months": months}


@router.get("/monthly-review")
async def monthly_review_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a monthly retrospective."""
    review = await generate_monthly_review(user.id, db)
    return {"review": review}


@router.get("/interview-prep")
async def interview_prep_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Quarterly summary + interview prep with STAR stories."""
    prep = await quarterly_interview_prep(user.id, db)
    return {"prep": prep}


@router.get("/focus-analytics")
async def focus_analytics_endpoint(
    days: int = Query(30, ge=7, le=90),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Focus sessions, interruptions, study hours, completion rates."""
    analytics = await get_focus_analytics(user.id, db, days=days)
    return analytics
