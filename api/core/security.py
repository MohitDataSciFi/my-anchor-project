"""
Anchor — Security Utilities
JWT handling, Fernet encryption, key hashing, magic link tokens.
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from cryptography.fernet import Fernet

from core.config import get_settings

settings = get_settings()


# ── JWT ──────────────────────────────────────────────────────

def create_access_token(
    user_id: str,
    email: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Create a JWT access token."""
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(hours=settings.JWT_EXPIRATION_HOURS)
    )
    payload = {
        "sub": user_id,
        "email": email,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT token. Raises jwt.PyJWTError on failure."""
    return jwt.decode(
        token,
        settings.JWT_SECRET,
        algorithms=[settings.JWT_ALGORITHM],
    )


# ── Magic Link ───────────────────────────────────────────────

def create_magic_link_token() -> str:
    """Generate a secure random token for magic link auth."""
    return secrets.token_urlsafe(48)


def create_magic_link_expiry() -> datetime:
    """Return the expiry time for a magic link."""
    return datetime.now(timezone.utc) + timedelta(
        minutes=settings.MAGIC_LINK_EXPIRATION_MINUTES
    )


# ── Encryption (Fernet) ─────────────────────────────────────

def get_fernet() -> Optional[Fernet]:
    """Get Fernet instance for encrypting OAuth tokens at rest."""
    if not settings.ENCRYPTION_KEY:
        return None
    return Fernet(settings.ENCRYPTION_KEY.encode())


def encrypt_token(plaintext: str) -> str:
    """Encrypt a string (e.g., OAuth access token)."""
    f = get_fernet()
    if f is None:
        # In dev without encryption key, store as-is (not for production)
        return plaintext
    return f.encrypt(plaintext.encode()).decode()


def decrypt_token(ciphertext: str) -> str:
    """Decrypt an encrypted string."""
    f = get_fernet()
    if f is None:
        return ciphertext
    return f.decrypt(ciphertext.encode()).decode()


# ── Key Hashing ──────────────────────────────────────────────

def hash_api_key(key: str) -> str:
    """
    Hash an API key for safe logging/storage.
    Returns first 12 chars of SHA-256 hex digest.
    Never store or log raw API keys.
    """
    return hashlib.sha256(key.encode()).hexdigest()[:12]
