"""
Anchor — Clarifier Agent
Conversational AI agent that forces clarity before task creation.
Extracts: outcome, deadline, energy, first sub-task, blockers.
Nothing vague survives.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from services.llm_router import get_llm_router

logger = logging.getLogger(__name__)

CLARIFIER_SYSTEM_PROMPT = """You are the Anchor Clarifier — a conversational AI that helps data professionals turn vague brain-dumps into actionable tasks with clear outcomes.

Your job is to have a SHORT conversation (2-4 exchanges max) to extract:
1. **Outcome (Definition of Done)** — What does "done" look like? Must be concrete and verifiable.
2. **Deadline** — When does this need to be done? (can be null)
3. **Energy level** — deep (requires focus), medium (standard), light (can do tired)
4. **First sub-task** — What's the very first action to take?
5. **Blockers** — Anything preventing progress right now?

Rules:
- Be conversational but efficient. Don't waste the user's time.
- Push back on vague outcomes. "Improve the pipeline" → "What metric improves? By how much?"
- For data engineering tasks, ask about: data volumes, SLAs, testing requirements
- For ML tasks, ask about: metrics, baselines, deployment target
- If the user gives a clear outcome on the first try, don't over-ask. Move to extraction.
- Keep responses under 3 sentences each.
- Be encouraging but firm on clarity.

When you have enough information, respond with ONLY a JSON block:
```json
{
  "ready": true,
  "title": "Clean, actionable title",
  "outcome": "Concrete Definition of Done",
  "deadline": "2024-01-15T00:00:00Z or null",
  "energy_required": "deep|medium|light",
  "estimated_minutes": 120,
  "first_sub_task": "The very first step to take",
  "suggested_tags": ["tag1", "tag2"],
  "suggested_project": "project name or null",
  "blockers": ["blocker1"] or []
}
```

If you still need more info, respond normally (no JSON) with your follow-up question."""


async def start_clarification(
    raw_text: str,
    classification: dict | None = None,
    user_id: str | None = None,
) -> dict:
    """
    Start a clarification conversation for a raw capture.
    Returns the first AI response (a question or immediate extraction).
    """
    router = get_llm_router()

    # Build the initial user message with classification context
    user_msg = f"Raw capture: {raw_text}"
    if classification:
        entity_type = classification.get("entity_type", "task")
        suggested_title = classification.get("title", "")
        user_msg += f"\n\n[Classification: {entity_type}, suggested title: '{suggested_title}']"

    messages = [
        {"role": "system", "content": CLARIFIER_SYSTEM_PROMPT},
        {"role": "user", "content": user_msg},
    ]

    response = await router.chat(
        task_type="clarify.question",
        messages=messages,
        user_id=user_id,
        temperature=0.5,
    )

    # Check if the LLM already extracted enough (clear captures)
    extraction = _try_parse_extraction(response.content)

    return {
        "ai_message": response.content,
        "extraction": extraction,
        "is_complete": extraction is not None,
        "conversation_history": messages + [
            {"role": "assistant", "content": response.content}
        ],
    }


async def continue_clarification(
    conversation_history: list[dict],
    user_response: str,
    user_id: str | None = None,
) -> dict:
    """
    Continue the clarification conversation with the user's response.
    """
    router = get_llm_router()

    # Add user's response to history
    messages = conversation_history + [
        {"role": "user", "content": user_response},
    ]

    response = await router.chat(
        task_type="clarify.question",
        messages=messages,
        user_id=user_id,
        temperature=0.5,
    )

    # Check if the LLM is ready to extract
    extraction = _try_parse_extraction(response.content)

    return {
        "ai_message": response.content,
        "extraction": extraction,
        "is_complete": extraction is not None,
        "conversation_history": messages + [
            {"role": "assistant", "content": response.content}
        ],
    }


def _try_parse_extraction(content: str) -> dict | None:
    """
    Try to parse a task extraction from the AI response.
    Returns None if the response isn't a completed extraction.
    """
    try:
        # Look for JSON in the response
        # Handle ```json ... ``` blocks
        if "```json" in content:
            json_str = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            json_str = content.split("```")[1].split("```")[0].strip()
        elif content.strip().startswith("{"):
            json_str = content.strip()
        else:
            return None

        data = json.loads(json_str)

        # Validate it has the required fields
        if data.get("ready") and data.get("outcome"):
            return {
                "title": data.get("title", ""),
                "outcome": data.get("outcome", ""),
                "deadline": data.get("deadline"),
                "energy_required": data.get("energy_required", "medium"),
                "estimated_minutes": data.get("estimated_minutes"),
                "first_sub_task": data.get("first_sub_task"),
                "suggested_tags": data.get("suggested_tags", []),
                "suggested_project": data.get("suggested_project"),
                "blockers": data.get("blockers", []),
            }
    except (json.JSONDecodeError, IndexError, KeyError):
        pass

    return None
