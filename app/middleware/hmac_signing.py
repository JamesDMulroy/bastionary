"""HMAC request signing middleware — RFC-style signed API requests.

Clients sign requests with a shared secret using HMAC-SHA256. The signature
covers method + path + timestamp + body hash, bound to a nonce to prevent replay.

Header protocol:
  X-Bastion-Timestamp: Unix epoch seconds (must be within 5-minute window)
  X-Bastion-Nonce: UUID or random hex (single-use, prevents replay)
  X-Bastion-Signature: HMAC-SHA256 hex over canonical string (see below)

Canonical string:
  METHOD\nPATH\nTIMESTAMP\nNONCE\nBODY_SHA256_HEX

API keys with the `hmac_signing_required` flag must use signed requests.
Regular Bearer JWT requests skip this middleware entirely.

Usage — add to a router dependency:
  from middleware.hmac_signing import require_hmac_signature
  @router.post("/sensitive", dependencies=[Depends(require_hmac_signature)])
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import time
from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db

logger = logging.getLogger("bastion.hmac_signing")

_REPLAY_WINDOW: set[str] = set()  # In-process nonce dedup; replace with Redis in production
_TIMESTAMP_WINDOW_SECONDS = 300   # 5 minutes


def _compute_signature(secret: str, method: str, path: str, timestamp: str, nonce: str, body: bytes) -> str:
    body_hash = hashlib.sha256(body).hexdigest()
    canonical = f"{method.upper()}\n{path}\n{timestamp}\n{nonce}\n{body_hash}"
    return hmac.new(secret.encode(), canonical.encode(), hashlib.sha256).hexdigest()


async def verify_hmac_signature(request: Request, db: AsyncSession) -> Optional[str]:
    """Verify HMAC signature on the request. Returns the API key ID on success."""
    timestamp = request.headers.get("X-Bastion-Timestamp", "")
    nonce = request.headers.get("X-Bastion-Nonce", "")
    signature = request.headers.get("X-Bastion-Signature", "")
    api_key_header = request.headers.get("X-API-Key", "")

    if not all([timestamp, nonce, signature, api_key_header]):
        return None  # Not a signed request; caller decides whether to reject

    # Timestamp window check
    try:
        ts = int(timestamp)
    except ValueError:
        raise HTTPException(400, "Invalid X-Bastion-Timestamp")

    now = int(time.time())
    if abs(now - ts) > _TIMESTAMP_WINDOW_SECONDS:
        raise HTTPException(401, "Request timestamp outside acceptable window (±5 minutes)")

    # Replay protection
    replay_key = f"{api_key_header}:{nonce}"
    if replay_key in _REPLAY_WINDOW:
        raise HTTPException(401, "Nonce already used — replay detected")

    # Load API key secret from DB
    from models.audit import ApiKey
    from sqlalchemy import select
    from utils.security import hash_token

    hashed = hash_token(api_key_header)
    result = await db.execute(select(ApiKey).where(ApiKey.key_hash == hashed, ApiKey.is_active == True))  # noqa: E712
    api_key_obj = result.scalar_one_or_none()
    if not api_key_obj:
        raise HTTPException(401, "Invalid API key for HMAC signing")

    # Compute expected signature
    body = await request.body()
    expected = _compute_signature(
        secret=api_key_header,  # Secret is the raw API key itself
        method=request.method,
        path=request.url.path,
        timestamp=timestamp,
        nonce=nonce,
        body=body,
    )

    if not hmac.compare_digest(expected, signature):
        logger.warning("hmac_signature_mismatch api_key_id=%s", api_key_obj.id)
        raise HTTPException(401, "HMAC signature verification failed")

    # Mark nonce as used
    _REPLAY_WINDOW.add(replay_key)
    if len(_REPLAY_WINDOW) > 10000:
        _REPLAY_WINDOW.clear()  # Simple overflow protection

    logger.info("hmac_signature_verified api_key_id=%s", api_key_obj.id)
    return str(api_key_obj.id)


async def require_hmac_signature(request: Request, db: AsyncSession = Depends(get_db)) -> str:
    """FastAPI dependency that requires a valid HMAC signature.

    Raises HTTP 401 if the request is not properly signed.
    """
    result = await verify_hmac_signature(request, db)
    if result is None:
        raise HTTPException(401, "HMAC signature required (X-Bastion-Timestamp, X-Bastion-Nonce, X-Bastion-Signature, X-API-Key)")
    return result
