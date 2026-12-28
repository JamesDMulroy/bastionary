"""OIDC client secret rotation service.

Supports overlapping secrets during a configurable grace period so clients can
rotate without a hard cutover.  The current secret is stored on OIDCClient
(client_secret_hash) for fast path validation; historical secrets live in
OIDCClientSecret for grace-period validation.
"""

import hmac
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.oidc import OIDCClient, OIDCClientSecret
from utils.errors import NotFoundError, ValidationError
from utils.security import hash_token

# How long an old secret remains valid after a rotation.
GRACE_PERIOD_HOURS = 24


async def _get_client(db: AsyncSession, client_id: str) -> OIDCClient:
    result = await db.execute(
        select(OIDCClient).where(OIDCClient.client_id == client_id, OIDCClient.enabled == True)
    )
    client = result.scalar_one_or_none()
    if not client:
        raise NotFoundError("OIDC Client", client_id)
    return client


async def rotate_client_secret(
    db: AsyncSession,
    client_id: str,
    grace_hours: int = GRACE_PERIOD_HOURS,
) -> dict:
    """Generate a new client secret, mark the old one with an expiry, and return
    the new plaintext secret (only ever returned once).

    Steps:
    1. Load the client and verify it exists.
    2. Preserve the current secret in OIDCClientSecret with an expiry.
    3. Generate a new secret, write its hash to OIDCClient and to OIDCClientSecret
       (is_current=True, no expiry).
    4. Return the new raw secret to the caller.
    """
    client = await _get_client(db, client_id)
    if (client.token_endpoint_auth_method or "") == "none":
        raise ValidationError("A public client has no secret to rotate")

    grace_expiry = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=grace_hours)

    # Archive the current primary secret if it exists
    if client.client_secret_hash:
        # Check if there's already an OIDCClientSecret row marked current; if not, create one.
        existing = await db.execute(
            select(OIDCClientSecret).where(
                OIDCClientSecret.client_id == client_id,
                OIDCClientSecret.is_current == True,
                OIDCClientSecret.revoked == False,
            )
        )
        current_row = existing.scalar_one_or_none()
        if current_row:
            # Demote it to grace-period status
            current_row.is_current = False
            current_row.expires_at = grace_expiry
        else:
            # First rotation — archive the bootstrap secret from client table
            old_secret_row = OIDCClientSecret(
                client_id=client_id,
                secret_hash=client.client_secret_hash,
                hint="[legacy]",
                is_current=False,
                expires_at=grace_expiry,
            )
            db.add(old_secret_row)

    # Generate fresh secret
    raw_secret = secrets.token_urlsafe(48)
    new_hash = hash_token(raw_secret)
    hint = raw_secret[:8]

    # Update the canonical hash on OIDCClient (fast-path auth)
    client.client_secret_hash = new_hash

    # Insert a current OIDCClientSecret row for audit trail
    new_secret_row = OIDCClientSecret(
        client_id=client_id,
        secret_hash=new_hash,
        hint=hint,
        is_current=True,
        expires_at=None,
    )
    db.add(new_secret_row)
    await db.flush()

    return {
        "client_id": client_id,
        "client_secret": raw_secret,  # Only time the plaintext is exposed
        "hint": hint,
        "grace_period_hours": grace_hours,
        "old_secret_expires_at": grace_expiry.isoformat(),
    }


async def list_client_secrets(db: AsyncSession, client_id: str) -> list[dict]:
    """Return metadata for all non-revoked secrets (never returns hashes).

    Expired grace-period secrets are included so operators can see the full
    rotation history; callers can filter on `expired` if needed.
    """
    await _get_client(db, client_id)  # 404 if unknown

    result = await db.execute(
        select(OIDCClientSecret)
        .where(
            OIDCClientSecret.client_id == client_id,
            OIDCClientSecret.revoked == False,
        )
        .order_by(OIDCClientSecret.created_at.desc())
    )
    rows = result.scalars().all()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    out = []
    for row in rows:
        expires_at = row.expires_at
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        expired = bool(expires_at and now > expires_at)
        out.append({
            "id": row.id,
            "hint": row.hint,
            "is_current": row.is_current,
            "expires_at": row.expires_at.isoformat() if row.expires_at else None,
            "expired": expired,
            "created_at": row.created_at.isoformat(),
        })
    return out


async def validate_client_secret_with_rotation(
    db: AsyncSession,
    client_id: str,
    client_secret: str,
) -> bool:
    """Validate a client secret against the current secret OR any non-expired
    grace-period secret.  Used during token exchange to support rolling rotation.
    """
    result = await db.execute(
        select(OIDCClient).where(OIDCClient.client_id == client_id, OIDCClient.enabled == True)
    )
    client = result.scalar_one_or_none()
    if not client:
        return False

    candidate_hash = hash_token(client_secret)

    # Fast path: matches the primary secret on OIDCClient.
    # Use hmac.compare_digest to defeat timing oracles even though the inputs
    # are SHA-256 digests rather than raw secrets.
    if client.client_secret_hash and hmac.compare_digest(
        candidate_hash, client.client_secret_hash
    ):
        return True

    # Grace-period check: look for non-expired archived secrets
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    grace_result = await db.execute(
        select(OIDCClientSecret).where(
            OIDCClientSecret.client_id == client_id,
            OIDCClientSecret.secret_hash == candidate_hash,
            OIDCClientSecret.revoked == False,
        )
    )
    grace_row = grace_result.scalar_one_or_none()
    if grace_row:
        if grace_row.expires_at is None:
            return True  # Current secret stored in rotation table
        exp = grace_row.expires_at
        if exp.tzinfo is not None:
            exp = exp.astimezone(timezone.utc).replace(tzinfo=None)
        return now <= exp

    return False
