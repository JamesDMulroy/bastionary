"""Magic link (passwordless) authentication service.

Replay/PKCE state is persisted, not in-memory: the PKCE S256 challenge rides
inside the signed magic-link JWT (so it is verified cross-worker and cannot be
tampered with), and the consumed token JTI is recorded in the
``magic_link_used_jti`` table via an atomic INSERT (a duplicate INSERT means the
link was already used and is rejected). Public function signatures are
unchanged.
"""

import logging
import secrets
import base64
import hashlib
import time

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timedelta, timezone

from models.user import User, Session
from models.magic_link_security import MagicLinkUsedJti
from utils.errors import AuthError
from utils.security import (
    create_access_token, create_refresh_token, decode_token, hash_token, hash_password,
)

logger = logging.getLogger("bastion.magic_link")

MAGIC_LINK_EXPIRE_MINUTES = 15

def generate_magic_link(email: str, code_challenge: str | None = None) -> str:
    """Create a signed JWT magic-link token with 15-min expiry.
    
    Optionally binds a PKCE code_challenge (S256) to the token. The challenge is
    carried as a signed JWT claim, so verify_magic_link enforces it on any
    worker without shared memory.
    """
    jti = secrets.token_urlsafe(16)
    extra = {"jti": jti}
    if code_challenge:
        extra["code_challenge"] = code_challenge
    return create_access_token(
        email,
        extra=extra,
        token_type="magic_link",
        expires_minutes=MAGIC_LINK_EXPIRE_MINUTES,
    )

async def verify_magic_link(db: AsyncSession, token: str, code_verifier: str | None = None) -> dict:
    """Validate a magic-link token, return user + session tokens.
    
    Creates the user if they don't exist yet (passwordless signup).
    Single-use: a token's jti is consumed on success and cannot be replayed.
    """
    payload = decode_token(token)
    if not payload or payload.get("type") != "magic_link":
        raise AuthError("Invalid or expired magic link")

    jti = payload.get("jti")
    if not jti:
        raise AuthError("Magic link token missing jti — refuse legacy tokens")

    # Single-use enforcement: atomically claim the jti by INSERTING it. A replay
    # loses the primary-key race -> IntegrityError -> already used. The insert is
    # done in its own savepoint so the duplicate does not abort the outer txn.
    expire_at = time.time() + (MAGIC_LINK_EXPIRE_MINUTES * 60) + 60
    try:
        async with db.begin_nested():
            db.add(MagicLinkUsedJti(jti=jti, expires_epoch=expire_at))
            await db.flush()
    except IntegrityError:
        raise AuthError("Magic link already used")

    # PKCE enforcement: if a challenge was bound to this token, verify it.
    challenge = payload.get("code_challenge")
    if challenge is not None:
        if not code_verifier:
            raise AuthError("PKCE code_verifier required for this magic link")
        digest = hashlib.sha256(code_verifier.encode()).digest()
        computed = base64.urlsafe_b64encode(digest).rstrip(b"=").decode()
        if computed != challenge:
            raise AuthError("PKCE verification failed")

    email: str = payload.get("sub", "")
    if not email:
        raise AuthError("Invalid magic link token")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        username = email.split("@")[0]
        base = username
        counter = 1
        while True:
            existing = await db.execute(select(User).where(User.username == username))
            if not existing.scalar_one_or_none():
                break
            username = f"{base}{counter}"
            counter += 1
        unusable_marker = f"!magic-link-{secrets.token_hex(16)}"
        user = User(
            email=email,
            username=username,
            display_name=username,
            password_hash=hash_password(unusable_marker),
            email_verified=True,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)

    if not user.is_active:
        raise AuthError("Account is deactivated")

    # Same policy as a password login: SSO-required organisations, lockout,
    # hooks, risk, flows and MFA all apply, and the tokens are session-bound.
    from services.auth import passwordless_login
    return await passwordless_login(db, user, "magic_link")
