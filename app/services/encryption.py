"""PII field encryption — Fernet symmetric encryption for sensitive columns.

Usage:
    from services.encryption import encrypt_field, decrypt_field, hash_field

    # Encrypt before storing
    user.email_encrypted = encrypt_field(raw_email)
    user.email_hash = hash_field(raw_email)     # deterministic, for lookups

    # Decrypt when reading
    raw_email = decrypt_field(user.email_encrypted)

    # Lookup by email (use hash column)
    stmt = select(User).where(User.email_hash == hash_field(raw_email))

Notes:
    - Falls back gracefully when no encryption key is configured (returns plaintext)
    - encrypt_field / decrypt_field are symmetric Fernet (AES-128-CBC + HMAC-SHA256)
    - hash_field uses HMAC-SHA256 with the same key material — deterministic for equality
      checks but does NOT reveal the raw value
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import logging
import os
from functools import lru_cache

from config import get_settings

settings = get_settings()

try:
    from cryptography.fernet import Fernet
    _HAS_CRYPTOGRAPHY = True
except ImportError:
    _HAS_CRYPTOGRAPHY = False


@lru_cache(maxsize=1)
def _get_fernet() -> Fernet | None:
    """Return a Fernet instance derived from BASTION_ENCRYPTION_KEY, or None."""
    if not _HAS_CRYPTOGRAPHY:
        return None
    raw = getattr(settings, 'encryption_key', '') or os.environ.get('BASTION_ENCRYPTION_KEY', '')
    if not raw:
        return None
    # Accept either a raw Fernet key (44-char base64url) or an arbitrary secret
    raw_bytes = raw.encode()
    if len(raw) == 44:
        try:
            return Fernet(raw_bytes)
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)
    # Derive a proper 32-byte key from the secret via HKDF-lite (SHA-256)
    key_bytes = hashlib.sha256(raw_bytes).digest()
    fernet_key = base64.urlsafe_b64encode(key_bytes)
    return Fernet(fernet_key)


@lru_cache(maxsize=1)
def _get_hmac_key() -> bytes:
    """Return 32-byte HMAC key for deterministic hashing."""
    raw = getattr(settings, 'encryption_key', '') or os.environ.get('BASTION_ENCRYPTION_KEY', '')
    if raw:
        return hashlib.sha256(b'hash|' + raw.encode()).digest()
    # Fallback: use JWT secret so lookups still work without encryption key
    jwt_secret = getattr(settings, 'jwt_secret', '') or 'bastionary-default-secret'
    return hashlib.sha256(b'hash|' + jwt_secret.encode()).digest()


def encrypt_field(value: str | None) -> str | None:
    """Encrypt a string field.  Returns base64url ciphertext, or plaintext if no key."""
    if value is None:
        return None
    f = _get_fernet()
    if f is None:
        return value
    return f.encrypt(value.encode()).decode()


def decrypt_field(value: str | None) -> str | None:
    """Decrypt a string field.  Returns plaintext, or the value as-is if no key / not encrypted."""
    if value is None:
        return None
    f = _get_fernet()
    if f is None:
        return value
    try:
        return f.decrypt(value.encode()).decode()
    except Exception:
        # Not encrypted (legacy plaintext) — return as-is
        return value


def hash_field(value: str | None) -> str | None:
    """Return a deterministic HMAC-SHA256 hex digest for equality lookups.

    Safe to store: reveals nothing about the raw value, but the same input
    always produces the same output (given the same key).
    """
    if value is None:
        return None
    key = _get_hmac_key()
    return hmac.new(key, value.encode(), hashlib.sha256).hexdigest()


def is_encryption_enabled() -> bool:
    """Return True if an encryption key is configured."""
    return _get_fernet() is not None
