"""
Anchor — Flashcard & Spaced Repetition Service
SM-2 algorithm implementation + auto-generation from pasted content.
"""

from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.note import Flashcard
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── SM-2 Algorithm ───────────────────────────────────────────

def sm2_update(
    quality: int,
    current_ease: float,
    current_interval: int,
) -> tuple[float, int]:
    """
    SM-2 spaced repetition algorithm.
    
    quality: 0-5 (0=blackout, 5=perfect)
    Returns: (new_ease, new_interval_days)
    """
    # Clamp quality
    quality = max(0, min(5, quality))

    # Update ease factor
    new_ease = current_ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    new_ease = max(1.3, new_ease)  # Minimum ease

    # Update interval
    if quality < 3:
        # Failed — reset to 1 day
        new_interval = 1
    elif current_interval == 1:
        new_interval = 1
    elif current_interval <= 6:
        new_interval = 6
    else:
        new_interval = math.ceil(current_interval * new_ease)

    # Cap at 365 days
    new_interval = min(365, new_interval)

    return new_ease, new_interval


# ── Review Engine ────────────────────────────────────────────

async def get_due_cards(
    user_id: str,
    db: AsyncSession,
    topic_id: str | None = None,
    limit: int = 20,
) -> list[Flashcard]:
    """Get flashcards due for review (next_review_at <= now)."""
    now = datetime.now(timezone.utc)

    query = (
        select(Flashcard)
        .where(Flashcard.next_review_at <= now)
    )

    # Scope by topic if provided
    if topic_id:
        query = query.where(Flashcard.topic_id == topic_id)

    # We need to filter by user — join through note or topic
    # For now, filter by topic's user or note's user
    from models.note import Note
    from models.study import StudyTopic

    query = (
        select(Flashcard)
        .outerjoin(Note, Flashcard.note_id == Note.id)
        .outerjoin(StudyTopic, Flashcard.topic_id == StudyTopic.id)
        .where(
            Flashcard.next_review_at <= now,
            (Note.user_id == user_id) | (StudyTopic.user_id == user_id),
        )
    )

    if topic_id:
        query = query.where(Flashcard.topic_id == topic_id)

    query = query.order_by(Flashcard.next_review_at.asc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def review_card(
    card_id: str,
    user_id: str,
    quality: int,
    db: AsyncSession,
) -> Flashcard | None:
    """
    Submit a review for a flashcard.
    quality: 0-5 (0=blackout, 5=perfect recall)
    """
    result = await db.execute(
        select(Flashcard).where(Flashcard.id == card_id)
    )
    card = result.scalar_one_or_none()
    if card is None:
        return None

    # Apply SM-2
    new_ease, new_interval = sm2_update(quality, card.ease, card.interval_days)
    card.ease = new_ease
    card.interval_days = new_interval
    card.next_review_at = datetime.now(timezone.utc) + timedelta(days=new_interval)

    await db.flush()
    logger.info(
        f"Card {card_id} reviewed: q={quality}, ease={new_ease:.2f}, "
        f"next in {new_interval}d"
    )
    return card


# ── Card CRUD ────────────────────────────────────────────────

async def create_card(
    db: AsyncSession,
    front: str,
    back: str,
    topic_id: str | None = None,
    note_id: str | None = None,
) -> Flashcard:
    card = Flashcard(
        front=front,
        back=back,
        topic_id=topic_id,
        note_id=note_id,
    )
    db.add(card)
    await db.flush()
    return card


async def list_cards(
    user_id: str,
    db: AsyncSession,
    topic_id: str | None = None,
    limit: int = 50,
) -> list[Flashcard]:
    from models.note import Note
    from models.study import StudyTopic

    query = (
        select(Flashcard)
        .outerjoin(Note, Flashcard.note_id == Note.id)
        .outerjoin(StudyTopic, Flashcard.topic_id == StudyTopic.id)
        .where(
            (Note.user_id == user_id) | (StudyTopic.user_id == user_id),
        )
    )
    if topic_id:
        query = query.where(Flashcard.topic_id == topic_id)

    query = query.order_by(Flashcard.created_at.desc()).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def delete_card(card_id: str, db: AsyncSession) -> bool:
    result = await db.execute(
        select(Flashcard).where(Flashcard.id == card_id)
    )
    card = result.scalar_one_or_none()
    if card is None:
        return False
    await db.delete(card)
    await db.flush()
    return True


# ── Auto-Generation from Content ─────────────────────────────

GENERATE_SYSTEM = """You are a flashcard generator. Given content (text, notes, or a pasted article),
create 5-8 high-quality flashcards.

Rules:
- Each card tests ONE concept
- Front should be a clear question
- Back should be a concise, precise answer (1-3 sentences max)
- Include a mix of: definitions, "why" questions, and "how" questions
- Avoid yes/no questions

Respond ONLY with valid JSON:
{
  "cards": [
    {"front": "What is X?", "back": "X is ..."},
    {"front": "Why does Y happen?", "back": "Because ..."}
  ]
}"""


async def auto_generate_cards(
    user_id: str,
    content: str,
    db: AsyncSession,
    topic_id: str | None = None,
    note_id: str | None = None,
) -> list[Flashcard]:
    """Auto-generate flashcards from pasted content using LLM."""
    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": GENERATE_SYSTEM},
                {"role": "user", "content": f"Generate flashcards from:\n\n{content[:2000]}"},
            ],
            user_id=user_id,
            temperature=0.3,
        )

        text = response.content.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(text)
    except Exception as e:
        logger.error(f"Flashcard auto-generation failed: {e}")
        return []

    cards = []
    for card_data in data.get("cards", []):
        front = card_data.get("front", "").strip()
        back = card_data.get("back", "").strip()
        if front and back:
            card = await create_card(
                db, front, back,
                topic_id=topic_id,
                note_id=note_id,
            )
            cards.append(card)

    logger.info(f"Auto-generated {len(cards)} flashcards")
    return cards


# ── Stats ────────────────────────────────────────────────────

async def get_flashcard_stats(
    user_id: str,
    db: AsyncSession,
    topic_id: str | None = None,
) -> dict:
    """Get flashcard stats: total, due, mastered."""
    all_cards = await list_cards(user_id, db, topic_id=topic_id, limit=500)
    now = datetime.now(timezone.utc)

    total = len(all_cards)
    due = sum(1 for c in all_cards if c.next_review_at <= now)
    mastered = sum(1 for c in all_cards if c.interval_days >= 30)
    learning = total - mastered

    return {
        "total": total,
        "due": due,
        "mastered": mastered,
        "learning": learning,
    }
