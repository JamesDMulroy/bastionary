"""WebAuthn DB-backed challenge store — replaces in-memory dicts.

Challenges survive server restarts and work across multiple app instances.
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import BigInteger, Column, String, DateTime, JSON, Boolean, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base

CHALLENGE_TTL_SECONDS = 300  # 5 minutes


class WebAuthnChallenge(Base):
    __tablename__ = "webauthn_challenges"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    challenge_type = Column(String(16), nullable=False, index=True)  # "registration" or "authentication"
    challenge = Column(String(256), nullable=False)
    user_id = Column(String(36), nullable=False, index=True)
    user_name = Column(String(128), nullable=True)
    rp_id = Column(String(256), nullable=False)
    allowed_credentials = Column(JSON, default=list)  # for auth challenges
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    expires_at = Column(DateTime, nullable=False)


class WebAuthnCredentialDB(Base):
    """Persistent WebAuthn credential store (replaces in-memory dict)."""
    __tablename__ = "webauthn_credentials"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    credential_id = Column(String(512), nullable=False, unique=True, index=True)
    public_key = Column(String(2048), nullable=False)
    sign_count = Column(BigInteger, default=0)  # integer for correct clone-detection compares
    user_id = Column(String(36), nullable=False, index=True)
    aaguid = Column(String(64), default="")
    device_name = Column(String(128), default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))


async def store_registration_challenge(
    db: AsyncSession, challenge_id: str, challenge: str,
    user_id: str, user_name: str, rp_id: str,
) -> None:
    """Store a registration challenge in the DB."""
    entry = WebAuthnChallenge(
        id=challenge_id,
        challenge_type="registration",
        challenge=challenge,
        user_id=user_id,
        user_name=user_name,
        rp_id=rp_id,
        expires_at=(datetime.now(timezone.utc) + timedelta(seconds=CHALLENGE_TTL_SECONDS)).replace(tzinfo=None),
    )
    db.add(entry)
    await db.flush()


async def get_registration_challenge(db: AsyncSession, challenge_id: str) -> dict | None:
    """Atomically consume (single-use) a registration challenge.

    Winning the consume is decided by a conditional UPDATE (used=True WHERE
    used=False) and its rowcount, so concurrent requests under multi-worker
    can never both consume the same challenge (replay window closed).
    """
    result = await db.execute(
        update(WebAuthnChallenge)
        .where(
            WebAuthnChallenge.id == challenge_id,
            WebAuthnChallenge.challenge_type == "registration",
            WebAuthnChallenge.used == False,
        )
        .values(used=True)
    )
    if result.rowcount != 1:
        return None

    r = await db.execute(
        select(WebAuthnChallenge).where(WebAuthnChallenge.id == challenge_id)
    )
    entry = r.scalar_one_or_none()
    if entry is None:
        return None
    await db.flush()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expires = entry.expires_at.replace(tzinfo=None) if entry.expires_at.tzinfo is not None else entry.expires_at
    # Already consumed above; an expired challenge is therefore burned and rejected.
    if now > expires:
        return None

    return {
        "challenge": entry.challenge,
        "user_id": entry.user_id,
        "user_name": entry.user_name,
        "rp_id": entry.rp_id,
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }


async def store_authentication_challenge(
    db: AsyncSession, challenge_id: str, challenge: str,
    user_id: str, rp_id: str, allowed_credentials: list[str],
) -> None:
    """Store an authentication challenge in the DB."""
    entry = WebAuthnChallenge(
        id=challenge_id,
        challenge_type="authentication",
        challenge=challenge,
        user_id=user_id,
        rp_id=rp_id,
        allowed_credentials=allowed_credentials,
        expires_at=(datetime.now(timezone.utc) + timedelta(seconds=CHALLENGE_TTL_SECONDS)).replace(tzinfo=None),
    )
    db.add(entry)
    await db.flush()


async def get_authentication_challenge(db: AsyncSession, challenge_id: str) -> dict | None:
    """Atomically consume (single-use) an authentication challenge.

    Winning the consume is decided by a conditional UPDATE and its rowcount, so
    concurrent requests under multi-worker can never both consume the same
    challenge (replay window closed).
    """
    result = await db.execute(
        update(WebAuthnChallenge)
        .where(
            WebAuthnChallenge.id == challenge_id,
            WebAuthnChallenge.challenge_type == "authentication",
            WebAuthnChallenge.used == False,
        )
        .values(used=True)
    )
    if result.rowcount != 1:
        return None

    r = await db.execute(
        select(WebAuthnChallenge).where(WebAuthnChallenge.id == challenge_id)
    )
    entry = r.scalar_one_or_none()
    if entry is None:
        return None
    await db.flush()

    now = datetime.now(timezone.utc).replace(tzinfo=None)
    expires = entry.expires_at.replace(tzinfo=None) if entry.expires_at.tzinfo is not None else entry.expires_at
    # Already consumed above; an expired challenge is therefore burned and rejected.
    if now > expires:
        return None

    return {
        "challenge": entry.challenge,
        "user_id": entry.user_id,
        "rp_id": entry.rp_id,
        "allowed_credentials": entry.allowed_credentials or [],
        "created_at": entry.created_at.isoformat() if entry.created_at else None,
    }


async def store_credential(
    db: AsyncSession, credential_id: str, public_key: str,
    sign_count: int, user_id: str, aaguid: str = "",
    device_name: str = "",
) -> None:
    """Store a WebAuthn credential in the DB."""
    cred = WebAuthnCredentialDB(
        credential_id=credential_id,
        public_key=public_key,
        sign_count=int(sign_count),
        user_id=user_id,
        aaguid=aaguid,
        device_name=device_name,
    )
    db.add(cred)
    await db.flush()


async def get_credentials_for_user(db: AsyncSession, user_id: str) -> list[dict]:
    """Get all credentials for a user from DB."""
    result = await db.execute(
        select(WebAuthnCredentialDB).where(WebAuthnCredentialDB.user_id == user_id)
    )
    creds = result.scalars().all()
    return [
        {
            "credential_id": c.credential_id,
            "public_key": c.public_key,
            "sign_count": int(c.sign_count or 0),
            "user_id": c.user_id,
            "aaguid": c.aaguid,
            "device_name": c.device_name,
            "created_at": c.created_at.isoformat() if c.created_at else None,
        }
        for c in creds
    ]


async def update_sign_count(db: AsyncSession, credential_id: str, new_count: int) -> None:
    """Update the sign count for a credential."""
    result = await db.execute(
        select(WebAuthnCredentialDB).where(WebAuthnCredentialDB.credential_id == credential_id)
    )
    cred = result.scalar_one_or_none()
    if cred:
        cred.sign_count = int(new_count)
        await db.flush()


async def delete_credential(db: AsyncSession, user_id: str, credential_id: str) -> bool:
    """Delete a specific credential."""
    result = await db.execute(
        select(WebAuthnCredentialDB).where(
            WebAuthnCredentialDB.user_id == user_id,
            WebAuthnCredentialDB.credential_id == credential_id,
        )
    )
    cred = result.scalar_one_or_none()
    if not cred:
        return False
    await db.delete(cred)
    await db.flush()
    return True


async def cleanup_expired_challenges(db: AsyncSession) -> int:
    """Remove expired and used challenges. Returns count deleted."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    result = await db.execute(
        select(WebAuthnChallenge).where(
            (WebAuthnChallenge.expires_at < now) | (WebAuthnChallenge.used == True)
        )
    )
    expired = result.scalars().all()
    count = len(expired)
    for entry in expired:
        await db.delete(entry)
    await db.flush()
    return count
