"""
Anchor — WhatsApp Webhook Router (Twilio)
Receives incoming WhatsApp messages via Twilio → routes to capture_service.
"""

from fastapi import APIRouter, Request, Form
from fastapi.responses import PlainTextResponse
import logging

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/webhooks/whatsapp", tags=["webhooks"])


@router.post("")
async def whatsapp_webhook(
    From: str = Form(...),
    Body: str = Form(""),
    NumMedia: str = Form("0"),
):
    """
    Receive incoming WhatsApp messages from Twilio.
    Twilio sends form-encoded POST data.
    """
    # Extract phone number (format: whatsapp:+1234567890)
    phone = From.replace("whatsapp:", "").strip()
    text = Body.strip()

    if not text:
        return _twiml_response("Send me any text to capture it in Anchor!")

    # Process as capture
    await _handle_capture(phone, text)
    return _twiml_response(
        f"✅ Captured: \"{text[:50]}{'...' if len(text) > 50 else ''}\""
    )


async def _handle_capture(phone: str, text: str):
    """Process incoming WhatsApp text as a capture."""
    from core.database import async_session_factory
    from sqlalchemy import select
    from models.user import User
    from models.capture import Capture

    async with async_session_factory() as db:
        # Find user by phone (stored in user profile)
        result = await db.execute(
            select(User).where(User.whatsapp_number == phone)
        )
        user = result.scalar_one_or_none()

        if user is None:
            logger.warning(f"WhatsApp message from unlinked number: {phone}")
            return

        capture = Capture(
            user_id=user.id,
            raw_text=text,
            channel="whatsapp",
        )
        db.add(capture)
        await db.commit()

        # Trigger classification
        try:
            from services.capture_service import classify_capture
            await classify_capture(capture.id, user.id, text, db)
            await db.commit()
        except Exception as e:
            logger.warning(f"WhatsApp capture classification failed: {e}")

        logger.info(f"WhatsApp capture from {phone}: {text[:50]}")


def _twiml_response(message: str) -> PlainTextResponse:
    """Generate a TwiML XML response for Twilio."""
    twiml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Response>"
        f"<Message>{message}</Message>"
        "</Response>"
    )
    return PlainTextResponse(content=twiml, media_type="text/xml")
