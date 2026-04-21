"""
Anchor — Integration Service
GitHub, Google Calendar, Gmail, Slack — webhook processors + OAuth helpers.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import get_settings
from core.security import decrypt_token
from models.integration import Integration
from models.task import Task
from models.enums import TaskStatus

logger = logging.getLogger(__name__)
settings = get_settings()


# ── Integration CRUD ─────────────────────────────────────────

async def get_integration(
    user_id: str, provider: str, db: AsyncSession
) -> Integration | None:
    result = await db.execute(
        select(Integration).where(
            Integration.user_id == user_id,
            Integration.provider == provider,
            Integration.status == "active",
        )
    )
    return result.scalar_one_or_none()


async def upsert_integration(
    user_id: str,
    provider: str,
    access_token_enc: str,
    refresh_token_enc: str | None,
    metadata_json: dict | None,
    db: AsyncSession,
) -> Integration:
    existing = await get_integration(user_id, provider, db)
    if existing:
        existing.access_token_enc = access_token_enc
        existing.refresh_token_enc = refresh_token_enc or existing.refresh_token_enc
        existing.metadata_json = metadata_json or existing.metadata_json
        existing.status = "active"
        await db.flush()
        return existing

    integration = Integration(
        user_id=user_id,
        provider=provider,
        access_token_enc=access_token_enc,
        refresh_token_enc=refresh_token_enc,
        metadata_json=metadata_json or {},
    )
    db.add(integration)
    await db.flush()
    return integration


async def list_integrations(user_id: str, db: AsyncSession) -> list[Integration]:
    result = await db.execute(
        select(Integration).where(Integration.user_id == user_id)
    )
    return list(result.scalars().all())


# ── GitHub Webhook Processor ─────────────────────────────────

async def process_github_webhook(
    event_type: str,
    payload: dict,
    db: AsyncSession,
) -> dict:
    """
    Process GitHub webhook events:
    - push → link commits to tasks (if commit msg contains ANCHOR-<task_id>)
    - pull_request.closed+merged → auto-close linked task
    """
    result = {"event": event_type, "processed": False}

    if event_type == "push":
        commits = payload.get("commits", [])
        for commit in commits:
            msg = commit.get("message", "")
            # Look for ANCHOR-<uuid> pattern in commit message
            import re
            matches = re.findall(r"ANCHOR-([a-f0-9\-]{36})", msg, re.IGNORECASE)
            for task_id in matches:
                task_result = await db.execute(
                    select(Task).where(Task.id == task_id)
                )
                task = task_result.scalar_one_or_none()
                if task:
                    task.last_touched_at = datetime.now(timezone.utc)
                    task.source_external_id = commit.get("id", "")[:20]
                    result["processed"] = True
                    logger.info(f"GitHub commit linked to task {task_id}")

    elif event_type == "pull_request":
        action = payload.get("action", "")
        pr = payload.get("pull_request", {})
        merged = pr.get("merged", False)

        if action == "closed" and merged:
            body = pr.get("body", "") or ""
            title = pr.get("title", "") or ""
            combined = f"{title} {body}"

            import re
            matches = re.findall(r"ANCHOR-([a-f0-9\-]{36})", combined, re.IGNORECASE)
            for task_id in matches:
                task_result = await db.execute(
                    select(Task).where(Task.id == task_id)
                )
                task = task_result.scalar_one_or_none()
                if task and task.status != TaskStatus.DONE.value:
                    task.status = TaskStatus.DONE.value
                    task.closed_at = datetime.now(timezone.utc)
                    task.closed_reason = "done"
                    result["processed"] = True
                    logger.info(f"GitHub PR merged → auto-closed task {task_id}")

    await db.flush()
    return result


# ── Google Calendar Sync ─────────────────────────────────────

async def sync_google_calendar(
    user_id: str,
    db: AsyncSession,
) -> list[dict]:
    """Fetch upcoming events from Google Calendar and create meeting records."""
    from models.meeting import Meeting

    integration = await get_integration(user_id, "google", db)
    if not integration or not integration.access_token_enc:
        return []

    try:
        access_token = decrypt_token(integration.access_token_enc)
    except Exception:
        logger.error("Failed to decrypt Google token")
        return []

    events = []
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://www.googleapis.com/calendar/v3/calendars/primary/events",
                headers={"Authorization": f"Bearer {access_token}"},
                params={
                    "maxResults": 10,
                    "singleEvents": True,
                    "orderBy": "startTime",
                    "timeMin": datetime.now(timezone.utc).isoformat(),
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                for item in data.get("items", []):
                    event_id = item.get("id", "")
                    # Check if already exists
                    existing = await db.execute(
                        select(Meeting).where(Meeting.external_event_id == event_id)
                    )
                    if existing.scalar_one_or_none():
                        continue

                    start = item.get("start", {})
                    end = item.get("end", {})
                    attendees = [a.get("email", "") for a in item.get("attendees", [])]

                    meeting = Meeting(
                        user_id=user_id,
                        external_event_id=event_id,
                        source="google_calendar",
                        title=item.get("summary", "Untitled"),
                        starts_at=start.get("dateTime"),
                        ends_at=end.get("dateTime"),
                        attendees=attendees,
                    )
                    db.add(meeting)
                    events.append({"title": meeting.title, "id": event_id})

                await db.flush()
                logger.info(f"Synced {len(events)} calendar events for user {user_id}")
            else:
                logger.warning(f"Calendar API error: {resp.status_code}")
    except Exception as e:
        logger.error(f"Calendar sync failed: {e}")

    return events


# ── Gmail → Task ─────────────────────────────────────────────

async def process_gmail_to_task(
    user_id: str,
    subject: str,
    body: str,
    sender: str,
    db: AsyncSession,
) -> dict:
    """Convert a forwarded Gmail message into a capture for classification."""
    from models.capture import Capture

    capture_text = f"[Gmail from {sender}] {subject}\n\n{body[:1500]}"
    capture = Capture(
        user_id=user_id,
        raw_text=capture_text,
        channel="gmail",
    )
    db.add(capture)
    await db.flush()

    # Trigger classification
    try:
        from services.capture_service import classify_capture
        await classify_capture(capture.id, user_id, capture_text, db)
        await db.flush()
    except Exception as e:
        logger.warning(f"Gmail capture classification failed: {e}")

    return {"capture_id": capture.id, "text": capture_text[:100]}


# ── Slack Status Sync ────────────────────────────────────────

async def update_slack_status(
    user_id: str,
    status_text: str,
    status_emoji: str,
    db: AsyncSession,
) -> bool:
    """Update user's Slack status (deep-work mode integration)."""
    integration = await get_integration(user_id, "slack", db)
    if not integration or not integration.access_token_enc:
        return False

    try:
        access_token = decrypt_token(integration.access_token_enc)
    except Exception:
        return False

    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://slack.com/api/users.profile.set",
                headers={"Authorization": f"Bearer {access_token}"},
                json={
                    "profile": {
                        "status_text": status_text,
                        "status_emoji": status_emoji,
                        "status_expiration": 0,
                    }
                },
            )
            data = resp.json()
            if data.get("ok"):
                logger.info(f"Slack status updated for user {user_id}")
                return True
            else:
                logger.warning(f"Slack API error: {data.get('error')}")
                return False
    except Exception as e:
        logger.error(f"Slack status update failed: {e}")
        return False


# ── Jira 2-Way Sync ──────────────────────────────────────────

async def sync_jira_issues(
    user_id: str,
    db: AsyncSession,
    project_key: str | None = None,
) -> dict:
    """
    Pull Jira issues → create/update Anchor tasks.
    Push Anchor task status changes → update Jira issues.
    """
    integration = await get_integration(user_id, "jira", db)
    if not integration or not integration.access_token_enc:
        return {"error": "Jira not connected"}

    try:
        access_token = decrypt_token(integration.access_token_enc)
    except Exception:
        return {"error": "Failed to decrypt Jira token"}

    cloud_id = (integration.metadata_json or {}).get("cloud_id", "")
    if not cloud_id:
        return {"error": "Jira cloud_id not found in metadata"}

    base_url = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3"
    headers = {"Authorization": f"Bearer {access_token}", "Accept": "application/json"}

    # --- Pull: Jira → Anchor ---
    jql = "assignee=currentUser() AND status NOT IN (Done) ORDER BY updated DESC"
    if project_key:
        jql = f"project={project_key} AND {jql}"

    pulled = 0
    pushed = 0

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{base_url}/search",
                headers=headers,
                params={"jql": jql, "maxResults": 20, "fields": "summary,status,priority"},
            )
            if resp.status_code == 200:
                issues = resp.json().get("issues", [])
                for issue in issues:
                    issue_key = issue.get("key", "")
                    fields = issue.get("fields", {})
                    summary = fields.get("summary", "")

                    # Check if task already exists
                    existing = await db.execute(
                        select(Task).where(Task.source_external_id == issue_key)
                    )
                    task = existing.scalar_one_or_none()

                    if not task:
                        # Create new task from Jira
                        task = Task(
                            user_id=user_id,
                            title=f"[Jira] {summary}",
                            source="jira",
                            source_external_id=issue_key,
                            status=TaskStatus.TODO.value,
                        )
                        db.add(task)
                        pulled += 1
                    else:
                        # Update title if changed
                        jira_title = f"[Jira] {summary}"
                        if task.title != jira_title:
                            task.title = jira_title

            # --- Push: Anchor → Jira ---
            # Find Anchor tasks linked to Jira that were closed
            closed_jira = await db.execute(
                select(Task).where(
                    Task.user_id == user_id,
                    Task.source == "jira",
                    Task.source_external_id.isnot(None),
                    Task.status == TaskStatus.DONE.value,
                    Task.closed_at.isnot(None),
                )
            )
            for task in closed_jira.scalars().all():
                try:
                    # Transition to Done in Jira
                    transitions_resp = await client.get(
                        f"{base_url}/issue/{task.source_external_id}/transitions",
                        headers=headers,
                    )
                    if transitions_resp.status_code == 200:
                        transitions = transitions_resp.json().get("transitions", [])
                        done_transition = next(
                            (t for t in transitions if "done" in t.get("name", "").lower()),
                            None,
                        )
                        if done_transition:
                            await client.post(
                                f"{base_url}/issue/{task.source_external_id}/transitions",
                                headers={**headers, "Content-Type": "application/json"},
                                json={"transition": {"id": done_transition["id"]}},
                            )
                            pushed += 1
                except Exception as e:
                    logger.warning(f"Jira push failed for {task.source_external_id}: {e}")

        await db.flush()
    except Exception as e:
        logger.error(f"Jira sync failed: {e}")
        return {"error": str(e)}

    logger.info(f"Jira sync: pulled={pulled}, pushed={pushed}")
    return {"pulled": pulled, "pushed": pushed}


# ── Notion Import/Export ─────────────────────────────────────

async def import_from_notion(
    user_id: str,
    database_id: str,
    db: AsyncSession,
) -> dict:
    """Import pages from a Notion database as notes."""
    from models.note import Note

    integration = await get_integration(user_id, "notion", db)
    if not integration or not integration.access_token_enc:
        return {"error": "Notion not connected"}

    try:
        access_token = decrypt_token(integration.access_token_enc)
    except Exception:
        return {"error": "Failed to decrypt Notion token"}

    imported = 0
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"https://api.notion.com/v1/databases/{database_id}/query",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Notion-Version": "2022-06-28",
                    "Content-Type": "application/json",
                },
                json={"page_size": 20},
            )
            if resp.status_code != 200:
                return {"error": f"Notion API error: {resp.status_code}"}

            pages = resp.json().get("results", [])
            for page in pages:
                page_id = page.get("id", "")
                props = page.get("properties", {})

                # Extract title
                title_prop = props.get("Name") or props.get("Title") or props.get("title")
                title = "Untitled"
                if title_prop:
                    title_items = title_prop.get("title", [])
                    if title_items:
                        title = title_items[0].get("plain_text", "Untitled")

                # Check if already imported
                existing = await db.execute(
                    select(Note).where(
                        Note.user_id == user_id,
                        Note.title == f"[Notion] {title}",
                    )
                )
                if existing.scalar_one_or_none():
                    continue

                # Fetch page content
                content_md = ""
                try:
                    blocks_resp = await client.get(
                        f"https://api.notion.com/v1/blocks/{page_id}/children",
                        headers={
                            "Authorization": f"Bearer {access_token}",
                            "Notion-Version": "2022-06-28",
                        },
                    )
                    if blocks_resp.status_code == 200:
                        blocks = blocks_resp.json().get("results", [])
                        for block in blocks:
                            btype = block.get("type", "")
                            block_data = block.get(btype, {})
                            rich_texts = block_data.get("rich_text", [])
                            text = " ".join(rt.get("plain_text", "") for rt in rich_texts)
                            if text:
                                if btype.startswith("heading"):
                                    level = btype[-1] if btype[-1].isdigit() else "2"
                                    content_md += f"{'#' * int(level)} {text}\n\n"
                                elif btype == "bulleted_list_item":
                                    content_md += f"- {text}\n"
                                elif btype == "numbered_list_item":
                                    content_md += f"1. {text}\n"
                                elif btype == "code":
                                    lang = block_data.get("language", "")
                                    content_md += f"```{lang}\n{text}\n```\n\n"
                                else:
                                    content_md += f"{text}\n\n"
                except Exception as e:
                    logger.warning(f"Notion block fetch failed: {e}")

                note = Note(
                    user_id=user_id,
                    title=f"[Notion] {title}",
                    content_md=content_md or None,
                    tags=["notion-import"],
                )
                db.add(note)
                imported += 1

        await db.flush()
    except Exception as e:
        logger.error(f"Notion import failed: {e}")
        return {"error": str(e)}

    logger.info(f"Notion import: {imported} pages")
    return {"imported": imported}


async def export_to_notion(
    user_id: str,
    note_id: str,
    database_id: str,
    db: AsyncSession,
) -> dict:
    """Export an Anchor note to a Notion database as a new page."""
    from models.note import Note

    integration = await get_integration(user_id, "notion", db)
    if not integration or not integration.access_token_enc:
        return {"error": "Notion not connected"}

    try:
        access_token = decrypt_token(integration.access_token_enc)
    except Exception:
        return {"error": "Failed to decrypt Notion token"}

    # Get the note
    note_result = await db.execute(
        select(Note).where(Note.id == note_id, Note.user_id == user_id)
    )
    note = note_result.scalar_one_or_none()
    if not note:
        return {"error": "Note not found"}

    # Build Notion page
    children = []
    if note.content_md:
        # Split into paragraphs
        for para in note.content_md.split("\n\n")[:50]:
            para = para.strip()
            if not para:
                continue
            children.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": para[:2000]}}]
                },
            })

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.notion.com/v1/pages",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Notion-Version": "2022-06-28",
                    "Content-Type": "application/json",
                },
                json={
                    "parent": {"database_id": database_id},
                    "properties": {
                        "Name": {"title": [{"text": {"content": note.title}}]},
                    },
                    "children": children,
                },
            )
            if resp.status_code in (200, 201):
                page_id = resp.json().get("id", "")
                return {"exported": True, "notion_page_id": page_id}
            else:
                return {"error": f"Notion API error: {resp.status_code}"}
    except Exception as e:
        logger.error(f"Notion export failed: {e}")
        return {"error": str(e)}

