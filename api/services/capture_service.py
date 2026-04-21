"""
Anchor — Capture Service
Accepts raw input from any channel, stores it, and triggers LLM classification.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.capture import Capture
from models.project import Project
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)

CLASSIFY_SYSTEM_PROMPT = """You are an AI assistant for a personal productivity system for data professionals.
Your job is to classify a raw capture (something the user dumped quickly) into one of these types:
- task: something that needs to be done
- note: information to remember
- idea: something to explore later
- question: something to research
- bug: a problem to fix
- meeting: a meeting note or action item
- reading: a paper, article, or book to read

Respond with ONLY a JSON object (no markdown, no extra text):
{
  "entity_type": "task|note|idea|question|bug|meeting|reading",
  "title": "Clean, concise title",
  "suggested_project": "project name or null",
  "suggested_tags": ["tag1", "tag2"],
  "confidence": 0.0-1.0,
  "needs_clarification": true/false,
  "clarification_questions": ["question1", "question2"]
}

Rules:
- If the capture is vague, set needs_clarification=true and suggest 2-3 clarifying questions
- For tasks, ALWAYS set needs_clarification=true (they need a Definition of Done)
- Confidence reflects how sure you are about the classification
- suggested_project should match existing project names if possible
"""


async def create_capture(
    user_id: str,
    raw_text: str,
    channel: str,
    db: AsyncSession,
    media_url: str | None = None,
    auto_classify: bool = True,
) -> dict:
    """
    Store a raw capture and optionally classify it via LLM.
    Returns the capture + classification result.
    """
    # Store raw capture
    capture = Capture(
        user_id=user_id,
        raw_text=raw_text,
        channel=channel,
        media_url=media_url,
    )
    db.add(capture)
    await db.flush()

    classification = None

    if auto_classify and raw_text:
        try:
            # Get user's existing projects for context
            projects_result = await db.execute(
                select(Project.name).where(Project.user_id == user_id)
            )
            project_names = [r[0] for r in projects_result.all()]

            # Build context message
            context = f"User's existing projects: {', '.join(project_names)}" if project_names else "No existing projects"

            router = get_llm_router()
            response = await router.chat(
                task_type="capture.classify",
                messages=[
                    {"role": "system", "content": CLASSIFY_SYSTEM_PROMPT},
                    {"role": "user", "content": f"Context: {context}\n\nRaw capture:\n{raw_text}"},
                ],
                user_id=user_id,
                temperature=0.3,
            )

            # Parse the JSON response
            content = response.content.strip()
            # Handle potential markdown code blocks
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()

            classification = json.loads(content)

            # Update capture with classification
            capture.resolved_entity_type = classification.get("entity_type")

            logger.info(
                f"Capture classified: {classification.get('entity_type')} "
                f"(confidence={classification.get('confidence', 0):.2f})"
            )

        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse classification JSON: {e}")
            classification = {
                "entity_type": "task",
                "title": raw_text[:100],
                "needs_clarification": True,
                "clarification_questions": [
                    "What's the specific outcome you want?",
                    "Any deadline for this?",
                ],
                "confidence": 0.0,
                "suggested_tags": [],
                "suggested_project": None,
            }
        except Exception as e:
            logger.error(f"Classification failed: {e}")
            # Don't fail the capture — just skip classification
            classification = None

    await db.flush()

    return {
        "capture": capture,
        "classification": classification,
    }


async def get_unclarified_captures(
    user_id: str, db: AsyncSession, limit: int = 50
) -> list[Capture]:
    """Get all unclarified captures for a user (inbox)."""
    result = await db.execute(
        select(Capture)
        .where(Capture.user_id == user_id, Capture.clarified == False)
        .order_by(Capture.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_unclarified_count(user_id: str, db: AsyncSession) -> int:
    """Count unclarified captures."""
    result = await db.execute(
        select(func.count(Capture.id))
        .where(Capture.user_id == user_id, Capture.clarified == False)
    )
    return result.scalar_one()


async def mark_clarified(
    capture_id: str,
    user_id: str,
    entity_type: str,
    entity_id: str,
    db: AsyncSession,
) -> Capture | None:
    """Mark a capture as clarified and link to the created entity."""
    result = await db.execute(
        select(Capture).where(
            Capture.id == capture_id, Capture.user_id == user_id
        )
    )
    capture = result.scalar_one_or_none()
    if capture is None:
        return None

    capture.clarified = True
    capture.resolved_entity_type = entity_type
    capture.resolved_entity_id = entity_id
    await db.flush()
    return capture
