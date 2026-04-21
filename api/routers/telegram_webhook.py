"""
Anchor — Telegram Bot Webhook Router
Receives incoming messages from Telegram → routes to capture_service.
Also provides a setup endpoint to register the webhook.
"""

from fastapi import APIRouter, Request, HTTPException
import httpx
import logging

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/webhooks/telegram", tags=["webhooks"])


@router.post("")
async def telegram_webhook(request: Request):
    """
    Receive incoming Telegram messages and route to capture_service.
    Telegram sends updates as JSON POST requests.
    """
    body = await request.json()

    # Extract message
    message = body.get("message") or body.get("edited_message")
    if not message:
        return {"ok": True}

    chat_id = str(message["chat"]["id"])
    text = message.get("text", "")

    if not text or text.startswith("/start"):
        await _send_reply(chat_id, "👋 Welcome to Anchor! Send me any text and I'll capture it for processing.")
        return {"ok": True}

    if text.startswith("/help"):
        await _send_reply(
            chat_id,
            "🔱 *Anchor Bot*\n\n"
            "Send me any text to capture it:\n"
            "  • Tasks, ideas, bugs, questions\n"
            "  • Everything gets auto-classified\n\n"
            "Commands:\n"
            "  /start — Welcome message\n"
            "  /help — This help text\n"
            "  /status — Your task stats",
        )
        return {"ok": True}

    if text.startswith("/status"):
        await _handle_status(chat_id)
        return {"ok": True}

    # Default: treat as a capture
    await _handle_capture(chat_id, text)
    return {"ok": True}


async def _handle_capture(chat_id: str, text: str):
    """Process incoming text as a capture."""
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.capture import Capture

    async with async_session_factory() as db:
        # Find user by telegram_chat_id
        result = await db.execute(
            select(User).where(User.telegram_chat_id == chat_id)
        )
        user = result.scalar_one_or_none()

        if user is None:
            await _send_reply(
                chat_id,
                "❌ Your Telegram account isn't linked to Anchor yet.\n"
                "Go to your Anchor settings and link your Telegram chat ID.",
            )
            return

        # Create capture
        capture = Capture(
            user_id=user.id,
            raw_text=text,
            channel="telegram",
        )
        db.add(capture)
        await db.commit()

        # Trigger classification (fire-and-forget)
        try:
            from services.capture_service import classify_capture
            await classify_capture(capture.id, user.id, text, db)
            await db.commit()
        except Exception as e:
            logger.warning(f"Telegram capture classification failed: {e}")

        await _send_reply(
            chat_id,
            f"✅ Captured! \"{text[:60]}{'...' if len(text) > 60 else ''}\"\n"
            "Check your Inbox in the web app to clarify it.",
        )


async def _handle_status(chat_id: str):
    """Send task stats to the user."""
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from services.task_service import get_task_stats

    async with async_session_factory() as db:
        result = await db.execute(
            select(User).where(User.telegram_chat_id == chat_id)
        )
        user = result.scalar_one_or_none()

        if user is None:
            await _send_reply(chat_id, "❌ Not linked. Set up in Anchor settings.")
            return

        stats = await get_task_stats(user.id, db)

        msg = (
            f"📊 *Your Anchor Stats*\n\n"
            f"Active: {stats['active']} | Doing: {stats['doing']}\n"
            f"Blocked: {stats['blocked']} | Stale: {stats['stale']}\n"
            f"Done: {stats['done']} | Closure: {stats['closure_rate']}%"
        )
        await _send_reply(chat_id, msg)


async def _send_reply(chat_id: str, text: str):
    """Send a Telegram message."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning("Telegram bot token not configured")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    async with httpx.AsyncClient(timeout=10) as client:
        try:
            await client.post(url, json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "Markdown",
            })
        except Exception as e:
            logger.error(f"Failed to send Telegram reply: {e}")


@router.post("/setup")
async def setup_telegram_webhook(request: Request):
    """
    Register the Telegram webhook URL.
    Call this once after deployment.
    Body: {"webhook_url": "https://your-domain.com/webhooks/telegram"}
    """
    body = await request.json()
    webhook_url = body.get("webhook_url")

    if not webhook_url:
        raise HTTPException(status_code=400, detail="webhook_url required")

    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        raise HTTPException(status_code=500, detail="TELEGRAM_BOT_TOKEN not configured")

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(
            f"https://api.telegram.org/bot{token}/setWebhook",
            json={"url": webhook_url},
        )
        return resp.json()
