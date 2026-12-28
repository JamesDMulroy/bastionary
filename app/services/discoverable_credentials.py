"""Discoverable credentials -- wraps WebAuthn credential DB for per-user listing/deletion."""
from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger("bastion.discoverable_credentials")

async def list_credentials(db: AsyncSession, user_id: str) -> list:
    from services.webauthn_challenges import WebAuthnCredentialDB
    result = await db.execute(
        select(WebAuthnCredentialDB).where(WebAuthnCredentialDB.user_id == user_id)
    )
    return [
        {
            "credential_id": c.credential_id,
            "aaguid": getattr(c, "aaguid", None),
            "sign_count": c.sign_count,
            "transports": getattr(c, "transports", None),
            "created_at": c.created_at.isoformat() if getattr(c, "created_at", None) else None
        }
        for c in result.scalars().all()
    ]

async def delete_credential(db: AsyncSession, user_id: str, credential_id: str) -> bool:
    from services.webauthn_challenges import WebAuthnCredentialDB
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
    logger.info("discoverable_credential_deleted user_id=%s", user_id)
    return True
