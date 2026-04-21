"""
Anchor — Study AI Service
Interactive AI modes: Quiz, Teach, Expand, Summarize, Generate Practice Tasks.
"""

from __future__ import annotations

import json
import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.study import StudyTopic, StudyContent
from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)


# ── Quiz Mode ────────────────────────────────────────────────

QUIZ_SYSTEM = """You are a Socratic tutor. Given a study topic and its content,
generate 5 quiz questions that test understanding (not just recall).

Mix question types: multiple choice, fill-in-the-blank, explain-why, and scenario-based.

Respond ONLY with valid JSON:
{
  "questions": [
    {
      "question": "...",
      "type": "multiple_choice|fill_blank|explain|scenario",
      "options": ["A", "B", "C", "D"],
      "correct_answer": "B",
      "explanation": "why this is correct"
    }
  ]
}

For explain and scenario types, omit options and correct_answer. Instead provide a "model_answer" field."""


async def quiz_me(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
) -> dict:
    """Generate quiz questions from topic content."""
    context = await _build_topic_context(topic_id, user_id, db)
    if not context:
        return {"error": "Topic not found or no content"}

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": QUIZ_SYSTEM},
                {"role": "user", "content": f"Quiz me on this topic:\n\n{context}"},
            ],
            user_id=user_id,
            temperature=0.6,
        )
        content = _parse_json(response.content)
        return content
    except Exception as e:
        logger.error(f"Quiz generation failed: {e}")
        return {"error": str(e)}


# ── Teach Mode ───────────────────────────────────────────────

TEACH_SYSTEM = """You are a patient technical tutor. Given a student's notes and study content,
explain the topic clearly using their own terminology and examples from their notes.

Rules:
- Start with the big picture, then drill into details
- Use analogies they would understand
- Reference their existing notes when possible
- Add "🔑 Key Insight" callouts for critical points
- End with "💡 Try this" — a hands-on exercise to cement understanding

Use markdown formatting."""


async def teach_me(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
    focus_area: str | None = None,
) -> str:
    """AI explains the topic using the user's own notes and content."""
    context = await _build_topic_context(topic_id, user_id, db)
    if not context:
        return "Topic not found or no content."

    prompt = f"Teach me this topic:\n\n{context}"
    if focus_area:
        prompt += f"\n\nFocus specifically on: {focus_area}"

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": TEACH_SYSTEM},
                {"role": "user", "content": prompt},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return response.content
    except Exception as e:
        logger.error(f"Teach mode failed: {e}")
        return f"Teaching failed: {e}"


# ── Expand Topic ─────────────────────────────────────────────

EXPAND_SYSTEM = """You are a curriculum designer. Given a study topic,
suggest 4-6 sub-topics that would provide comprehensive coverage.

Respond ONLY with valid JSON:
{
  "subtopics": [
    {
      "title": "Sub-topic title",
      "description": "What this covers and why it matters",
      "icon": "emoji",
      "priority": "must_know|good_to_know|advanced"
    }
  ]
}

Order from foundational → advanced. Be specific to the domain."""


async def expand_topic(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
) -> dict:
    """Suggest sub-topics to break down a study area."""
    context = await _build_topic_context(topic_id, user_id, db)
    if not context:
        return {"error": "Topic not found"}

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": EXPAND_SYSTEM},
                {"role": "user", "content": f"Suggest sub-topics for:\n\n{context}"},
            ],
            user_id=user_id,
            temperature=0.4,
        )
        return _parse_json(response.content)
    except Exception as e:
        logger.error(f"Expand topic failed: {e}")
        return {"error": str(e)}


# ── Summarize ────────────────────────────────────────────────

SUMMARIZE_SYSTEM = """You are a technical writer. Given a study topic and all its content,
create a concise 1-page cheat sheet in markdown.

Include:
- **What it is** (1-2 sentences)
- **Key Concepts** (bullet points)
- **Common Gotchas** (if any)
- **Quick Reference** (code snippets, formulas, or commands)
- **When to Use / When Not To**

Keep it scannable — someone should be able to review this in 2 minutes."""


async def summarize_topic(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
) -> str:
    """Generate a 1-page cheat sheet for a topic."""
    context = await _build_topic_context(topic_id, user_id, db)
    if not context:
        return "Topic not found or no content."

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": SUMMARIZE_SYSTEM},
                {"role": "user", "content": f"Create a cheat sheet for:\n\n{context}"},
            ],
            user_id=user_id,
            temperature=0.3,
        )
        return response.content
    except Exception as e:
        logger.error(f"Summarize failed: {e}")
        return f"Summarization failed: {e}"


# ── Generate Practice Tasks ──────────────────────────────────

PRACTICE_SYSTEM = """You are a practice task generator. Given a study topic,
create 3-5 hands-on practice tasks that would help cement understanding.

Respond ONLY with valid JSON:
{
  "tasks": [
    {
      "title": "Build a ...",
      "outcome": "You can verify success when ...",
      "difficulty": "beginner|intermediate|advanced",
      "estimated_minutes": 30,
      "description": "Step-by-step guidance"
    }
  ]
}

Tasks should be practical (code something, build something, analyze something)
not theoretical (read about, watch a video). Order from easy → hard."""


async def generate_practice_tasks(
    topic_id: str,
    user_id: str,
    db: AsyncSession,
) -> dict:
    """Generate practice tasks for a study topic."""
    context = await _build_topic_context(topic_id, user_id, db)
    if not context:
        return {"error": "Topic not found"}

    try:
        router = get_llm_router()
        response = await router.chat(
            task_type="study.ai",
            messages=[
                {"role": "system", "content": PRACTICE_SYSTEM},
                {"role": "user", "content": f"Generate practice tasks for:\n\n{context}"},
            ],
            user_id=user_id,
            temperature=0.5,
        )
        return _parse_json(response.content)
    except Exception as e:
        logger.error(f"Practice task generation failed: {e}")
        return {"error": str(e)}


# ── Helpers ──────────────────────────────────────────────────

async def _build_topic_context(
    topic_id: str, user_id: str, db: AsyncSession
) -> str | None:
    """Build a rich context string from topic + content blocks."""
    result = await db.execute(
        select(StudyTopic).where(
            StudyTopic.id == topic_id,
            StudyTopic.user_id == user_id,
        )
    )
    topic = result.scalar_one_or_none()
    if topic is None:
        return None

    context = f"Topic: {topic.title}\n"
    if topic.description:
        context += f"Description: {topic.description}\n"
    context += f"Confidence level: {topic.confidence}/5\n\n"

    # Get content blocks
    content_result = await db.execute(
        select(StudyContent)
        .where(StudyContent.topic_id == topic_id)
        .order_by(StudyContent.position.asc())
    )
    blocks = list(content_result.scalars().all())

    if blocks:
        context += "Content blocks:\n"
        for block in blocks:
            context += f"\n[{block.block_type.upper()}] {block.title or 'Untitled'}\n"
            if block.content_md:
                context += f"{block.content_md[:500]}\n"

    return context


def _parse_json(content: str) -> dict:
    """Parse JSON from LLM response, handling markdown code fences."""
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)
