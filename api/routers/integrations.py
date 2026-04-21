"""
Anchor — Integrations Router
GitHub webhook, Google Calendar sync, Slack status, OAuth callback.
"""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from core.database import get_db
from core.dependencies import get_current_user
from models.user import User
from services.integration_service import (
    process_github_webhook,
    sync_google_calendar,
    update_slack_status,
    list_integrations,
    upsert_integration,
)

router = APIRouter(prefix="/integrations", tags=["integrations"])


# ── GitHub Webhook ───────────────────────────────────────────

@router.post("/github/webhook")
async def github_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """
    Receive GitHub webhook events.
    Processes push (commit→task link) and pull_request (merge→auto-close).
    """
    event_type = request.headers.get("X-GitHub-Event", "ping")
    if event_type == "ping":
        return {"ok": True, "event": "ping"}

    payload = await request.json()
    result = await process_github_webhook(event_type, payload, db)
    return result


# ── Google Calendar ──────────────────────────────────────────

@router.post("/google/sync")
async def sync_calendar_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Sync upcoming events from Google Calendar."""
    events = await sync_google_calendar(user.id, db)
    return {"synced": len(events), "events": events}


# ── Slack Status ─────────────────────────────────────────────

class SlackStatusRequest(BaseModel):
    status_text: str = "Deep Work 🎯"
    status_emoji: str = ":dart:"


@router.post("/slack/status")
async def set_slack_status(
    body: SlackStatusRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update Slack status for deep-work mode."""
    success = await update_slack_status(
        user.id, body.status_text, body.status_emoji, db
    )
    if not success:
        raise HTTPException(status_code=503, detail="Slack integration not configured or failed")
    return {"ok": True}


# ── List Integrations ────────────────────────────────────────

@router.get("")
async def list_integrations_endpoint(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List all connected integrations for the user."""
    integrations = await list_integrations(user.id, db)
    return {
        "integrations": [
            {
                "id": i.id,
                "provider": i.provider,
                "status": i.status,
                "connected_at": str(i.created_at),
                "metadata": i.metadata_json,
            }
            for i in integrations
        ]
    }


# ── Jira 2-Way Sync ─────────────────────────────────────────

class JiraSyncRequest(BaseModel):
    project_key: str | None = None


@router.post("/jira/sync")
async def sync_jira_endpoint(
    body: JiraSyncRequest | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """2-way sync with Jira: pull issues → tasks, push done → transitions."""
    from services.integration_service import sync_jira_issues
    result = await sync_jira_issues(
        user.id, db,
        project_key=body.project_key if body else None,
    )
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result


# ── Notion Import/Export ─────────────────────────────────────

class NotionImportRequest(BaseModel):
    database_id: str


class NotionExportRequest(BaseModel):
    note_id: str
    database_id: str


@router.post("/notion/import")
async def notion_import_endpoint(
    body: NotionImportRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Import pages from a Notion database as Anchor notes."""
    from services.integration_service import import_from_notion
    result = await import_from_notion(user.id, body.database_id, db)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result


@router.post("/notion/export")
async def notion_export_endpoint(
    body: NotionExportRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Export an Anchor note to a Notion database."""
    from services.integration_service import export_to_notion
    result = await export_to_notion(user.id, body.note_id, body.database_id, db)
    if "error" in result:
        raise HTTPException(status_code=503, detail=result["error"])
    return result
