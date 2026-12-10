"""Custom JWT claims — per-user custom claims injected into access tokens.

Mirrors Auth0's app_metadata/user_metadata and Clerk's custom claims.
Claims are stored in the DB and merged into JWT payloads at token creation time.
"""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, JSON, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base


class UserClaims(Base):
    __tablename__ = "user_claims"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), nullable=False, index=True, unique=True)
    public_claims = Column(JSON, default=dict)   # included in access tokens
    private_claims = Column(JSON, default=dict)   # included only in ID tokens / userinfo
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


# Max total size of claims JSON (prevent abuse)
MAX_CLAIMS_SIZE = 4096


async def get_claims(db: AsyncSession, user_id: str) -> dict:
    """Get all custom claims for a user."""
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        return {"public_claims": {}, "private_claims": {}}
    return {
        "public_claims": row.public_claims or {},
        "private_claims": row.private_claims or {},
    }


async def set_public_claims(db: AsyncSession, user_id: str, claims: dict) -> dict:
    """Set public claims (included in access tokens)."""
    _validate_claims(claims)
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()

    if row:
        row.public_claims = claims
        row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        row = UserClaims(user_id=user_id, public_claims=claims)
        db.add(row)

    await db.flush()
    return {"public_claims": claims}


async def set_private_claims(db: AsyncSession, user_id: str, claims: dict) -> dict:
    """Set private claims (included in ID tokens / userinfo only)."""
    _validate_claims(claims)
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()

    if row:
        row.private_claims = claims
        row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        row = UserClaims(user_id=user_id, private_claims=claims)
        db.add(row)

    await db.flush()
    return {"private_claims": claims}


async def merge_public_claims(db: AsyncSession, user_id: str, claims: dict) -> dict:
    """Merge claims into existing public claims (shallow merge)."""
    _validate_claims(claims)
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()

    if row:
        existing = row.public_claims or {}
        existing.update(claims)
        _validate_claims(existing)
        row.public_claims = existing
        row.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        row = UserClaims(user_id=user_id, public_claims=claims)
        db.add(row)

    await db.flush()
    return {"public_claims": row.public_claims}


async def delete_claims(db: AsyncSession, user_id: str) -> bool:
    """Delete all custom claims for a user."""
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        return False
    await db.delete(row)
    await db.flush()
    return True


async def get_public_claims_for_token(db: AsyncSession, user_id: str) -> dict:
    """Get public claims to be injected into access tokens. Returns empty dict if none."""
    result = await db.execute(select(UserClaims).where(UserClaims.user_id == user_id))
    row = result.scalar_one_or_none()
    if not row:
        return {}
    return row.public_claims or {}


# Reserved JWT claim names that cannot be overridden
_RESERVED = {"sub", "iss", "aud", "exp", "iat", "nbf", "jti", "type"}


def _validate_claims(claims: dict) -> None:
    """Validate claims dict — check size limits and reserved names."""
    if not isinstance(claims, dict):
        raise ValueError("Claims must be a JSON object")

    for key in claims:
        if key in _RESERVED:
            raise ValueError(f"Cannot override reserved claim: {key}")
        if not isinstance(key, str):
            raise ValueError("Claim keys must be strings")

    serialized = json.dumps(claims, default=str)
    if len(serialized) > MAX_CLAIMS_SIZE:
        raise ValueError(f"Claims exceed max size ({MAX_CLAIMS_SIZE} bytes)")
