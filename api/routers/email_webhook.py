"""
Anchor — Email Inbound Webhook Router (Resend)
Receives inbound emails via Resend webhook → routes to capture_service.
"""

from fastapi import APIRouter, Request, HTTPException
import logging

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/webhooks/email", tags=["webhooks"])


@router.post("")
async def email_inbound_webhook(request: Request):
    """
    Receive inbound emails from Resend.
    Resend sends JSON payloads for inbound emails.
    Docs: https://resend.com/docs/dashboard/webhooks/introduction
    """
    body = await request.json()

    event_type = body.get("type", "")

    # Only process inbound emails
    if event_type != "email.received":
        return {"ok": True, "skipped": event_type}

    data = body.get("data", {})
    from_email = data.get("from", "")
    subject = data.get("subject", "")
    text_body = data.get("text", "") or data.get("html", "")

    if not from_email or not text_body:
        return {"ok": True, "skipped": "empty"}

    # Build capture text from email
    capture_text = f"[Email] {subject}\n\n{text_body[:2000]}"

    await _handle_email_capture(from_email, capture_text, subject)
    return {"ok": True, "processed": True}


async def _handle_email_capture(
    from_email: str, text: str, subject: str
):
    """Process inbound email as a capture."""
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.capture import Capture

    async with async_session_factory() as db:
        # Find user by email
        result = await db.execute(
            select(User).where(User.email == from_email)
        )
        user = result.scalar_one_or_none()

        if user is None:
            logger.warning(f"Email from unlinked address: {from_email}")
            return

        capture = Capture(
            user_id=user.id,
            raw_text=text,
            channel="email",
        )
        db.add(capture)
        await db.commit()

        # Trigger classification
        try:
            from services.capture_service import classify_capture
            await classify_capture(capture.id, user.id, text, db)
            await db.commit()
        except Exception as e:
            logger.warning(f"Email capture classification failed: {e}")

        # Send confirmation reply
        try:
            from services.notification_service import send_email
            await send_email(
                from_email,
                f"✅ Anchor captured: {subject[:50]}",
                f"<p>Your email has been captured and will appear in your Inbox.</p>"
                f"<p><em>\"{text[:100]}...\"</em></p>",
            )
        except Exception:
            pass

        logger.info(f"Email capture from {from_email}: {subject[:50]}")
