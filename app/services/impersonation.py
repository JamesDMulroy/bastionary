"""User impersonation service — admins can act as another user for support purposes."""

import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import String, DateTime, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import select

from database import Base
from utils.errors import ForbiddenError, NotFoundError, AuthError

logger = logging.getLogger("bastion.impersonation")

_TOKEN_TTL_HOURS = 1


# ── ORM model ──────────────────────────────────────────────────────────────────

class ImpersonationToken(Base):
    __tablename__ = "impersonation_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    admin_user_id: Mapped[str] = mapped_column(String(36), index=True)
    target_user_id: Mapped[str] = mapped_column(String(36), index=True)
    token_hash: Mapped[str] = mapped_column(String(128))
    # JWT id (jti) of the issued access token. Used by middleware/auth.get_current_user
    # to bind the JWT to this DB row, so revocation (ended_at) takes effect immediately.
    jti: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


# ── Helpers ────────────────────────────────────────────────────────────────────

def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _serialize(rec: ImpersonationToken) -> dict:
    return {
        "id": rec.id,
        "admin_user_id": rec.admin_user_id,
        "target_user_id": rec.target_user_id,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "expires_at": rec.expires_at.isoformat() if rec.expires_at else None,
        "ended_at": rec.ended_at.isoformat() if rec.ended_at else None,
        "active": rec.ended_at is None,
    }


# ── Public API ─────────────────────────────────────────────────────────────────

async def create_impersonation_token(
    db: AsyncSession, admin_id: str, target_user_id: str
) -> dict:
    """Create a short-lived impersonation JWT. Admin must be superadmin."""
    from models.user import User
    from utils.security import create_access_token

    # Verify admin is superadmin
    result = await db.execute(select(User).where(User.id == admin_id))
    admin = result.scalar_one_or_none()
    if not admin:
        raise NotFoundError("User", admin_id)
    if not admin.is_superadmin:
        raise ForbiddenError("Only superadmins can impersonate users")

    # Verify target exists
    result = await db.execute(select(User).where(User.id == target_user_id))
    target = result.scalar_one_or_none()
    if not target:
        raise NotFoundError("User", target_user_id)
    if str(target.id) == str(admin.id):
        raise ForbiddenError("Cannot impersonate yourself")
    if target.is_superadmin:
        # A token for another superadmin would act with that person's full
        # rights while the audit trail names them, not the caller.
        raise ForbiddenError("Superadmin accounts cannot be impersonated")

    raw_token = secrets.token_urlsafe(48)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expires = now + timedelta(hours=_TOKEN_TTL_HOURS)

    # Pre-generate the JWT id so we can both embed it in the JWT and persist it
    # on the DB row. middleware/auth.get_current_user uses this binding to enforce
    # immediate revocation when end_impersonation is called.
    jti = secrets.token_hex(16)

    record = ImpersonationToken(
        admin_user_id=admin_id,
        target_user_id=target_user_id,
        token_hash=_hash_token(raw_token),
        jti=jti,
        expires_at=expires,
    )
    db.add(record)
    await db.flush()

    # Create an access token with impersonation claims. The `jti` claim is the
    # binding key to the ImpersonationToken row.
    access_token = create_access_token(
        target_user_id,
        extra={
            "impersonating": True,
            "original_user_id": admin_id,
            "impersonation_id": record.id,
            "jti": jti,
        },
        expires_minutes=_TOKEN_TTL_HOURS * 60,
    )

    # Audit log. No audit row, no token: the error propagates and the caller's
    # transaction (which holds the impersonation row) is rolled back.
    from models.audit import AuditLog
    db.add(AuditLog(
        user_id=admin_id,
        command="USER.IMPERSONATE",
        params={"target_user_id": target_user_id},
        result="success",
        ip_address=None,
    ))
    await db.flush()

    logger.warning("impersonation_started admin=%s target=%s id=%s", admin_id, target_user_id, record.id)

    return {
        "impersonation_id": record.id,
        "access_token": access_token,
        "target_user_id": target_user_id,
        "admin_user_id": admin_id,
        "expires_at": expires.isoformat(),
        "token_type": "bearer",
    }


async def end_impersonation(db: AsyncSession, impersonation_id: str) -> dict:
    """Mark an impersonation session as ended.

    Idempotent: calling twice is a no-op on the second call and still returns
    success, so callers (and retried webhooks) don't see spurious errors.
    """
    result = await db.execute(
        select(ImpersonationToken).where(ImpersonationToken.id == impersonation_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise NotFoundError("ImpersonationToken", impersonation_id)
    if record.ended_at is not None:
        # Already ended — idempotent success.
        logger.info("impersonation_end_noop id=%s already_ended_at=%s",
                    impersonation_id, record.ended_at.isoformat())
        return {
            "ended": True,
            "impersonation_id": impersonation_id,
            "already_ended": True,
            "ended_at": record.ended_at.isoformat(),
        }
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    record.ended_at = now
    await db.flush()
    logger.info("impersonation_ended id=%s", impersonation_id)
    return {
        "ended": True,
        "impersonation_id": impersonation_id,
        "already_ended": False,
        "ended_at": now.isoformat(),
    }


async def validate_impersonation(db: AsyncSession, impersonation_id: str) -> dict:
    """Return impersonation record and validate it is still active."""
    result = await db.execute(
        select(ImpersonationToken).where(ImpersonationToken.id == impersonation_id)
    )
    record = result.scalar_one_or_none()
    if not record:
        raise NotFoundError("ImpersonationToken", impersonation_id)

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if record.ended_at is not None:
        raise AuthError("Impersonation session has already ended")
    if record.expires_at < now:
        raise AuthError("Impersonation token has expired")

    return _serialize(record)


async def get_impersonation_status(db: AsyncSession, admin_user_id: str) -> dict:
    """List recent impersonation sessions for an admin user."""
    result = await db.execute(
        select(ImpersonationToken)
        .where(ImpersonationToken.admin_user_id == admin_user_id)
        .order_by(ImpersonationToken.created_at.desc())
        .limit(20)
    )
    records = result.scalars().all()
    return {"sessions": [_serialize(r) for r in records], "total": len(records)}
