"""
Anchor — Notification Service
Dispatches messages via Telegram, WhatsApp (Twilio), and Email (Resend).
All notifications pass through focus_service.should_send().
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from enum import Enum

import httpx

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class Channel(str, Enum):
    TELEGRAM = "telegram"
    WHATSAPP = "whatsapp"
    EMAIL = "email"


async def send_telegram(chat_id: str, text: str) -> bool:
    """Send a message via Telegram Bot API."""
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning("Telegram bot token not configured")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(url, json={
                "chat_id": chat_id,
                "text": text,
                "parse_mode": "Markdown",
            })
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Telegram send failed: {e}")
        return False


async def send_whatsapp(to_number: str, text: str) -> bool:
    """Send a message via Twilio WhatsApp."""
    sid = settings.TWILIO_ACCOUNT_SID
    token = settings.TWILIO_AUTH_TOKEN
    from_num = settings.TWILIO_WHATSAPP_FROM

    if not all([sid, token, from_num]):
        logger.warning("Twilio WhatsApp not configured")
        return False

    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                url,
                auth=(sid, token),
                data={
                    "From": f"whatsapp:{from_num}",
                    "To": f"whatsapp:{to_number}",
                    "Body": text,
                },
            )
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")
        return False


async def send_email(to_email: str, subject: str, body_html: str) -> bool:
    """Send an email via Resend API."""
    api_key = settings.RESEND_API_KEY
    if not api_key:
        logger.warning("Resend API key not configured")
        return False

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "from": "Anchor <notifications@anchor.dev>",
                    "to": [to_email],
                    "subject": subject,
                    "html": body_html,
                },
            )
            resp.raise_for_status()
            return True
    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False


async def dispatch(
    channel: Channel | str,
    recipient: str,
    message: str,
    subject: str | None = None,
) -> bool:
    """
    Dispatch a notification to the appropriate channel.
    """
    ch = Channel(channel) if isinstance(channel, str) else channel

    if ch == Channel.TELEGRAM:
        return await send_telegram(recipient, message)
    elif ch == Channel.WHATSAPP:
        return await send_whatsapp(recipient, message)
    elif ch == Channel.EMAIL:
        html = f"<div style='font-family:sans-serif;'>{message.replace(chr(10), '<br>')}</div>"
        return await send_email(recipient, subject or "Anchor Notification", html)
    else:
        logger.warning(f"Unknown channel: {channel}")
        return False
