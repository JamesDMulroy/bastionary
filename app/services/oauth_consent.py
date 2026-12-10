"""OAuth consent grant service — manage remembered scope approvals."""

from datetime import datetime, timedelta, timezone
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from models.oauth_consent import OAuthConsentGrant
from utils.errors import BastionError


async def check_consent(db: AsyncSession, user_id: str, client_id: str, scopes: str) -> bool:
    """Check if user has a valid remembered consent for these scopes."""
    result = await db.execute(
        select(OAuthConsentGrant).where(
            OAuthConsentGrant.user_id == user_id,
            OAuthConsentGrant.client_id == client_id,
        )
    )
    grant = result.scalar_one_or_none()
    if not grant:
        return False
    if grant.expires_at and grant.expires_at < datetime.now(timezone.utc).replace(tzinfo=None):
        await db.delete(grant)
        await db.commit()
        return False
    requested = set(scopes.split())
    approved = set(grant.scopes.split())
    return requested.issubset(approved)


async def approve_consent(
    db: AsyncSession, user_id: str, client_id: str, scopes: str,
    remember: bool = True, ttl_days: int = 365,
) -> dict:
    """Record user's consent approval for a client's requested scopes."""
    result = await db.execute(
        select(OAuthConsentGrant).where(
            OAuthConsentGrant.user_id == user_id,
            OAuthConsentGrant.client_id == client_id,
        )
    )
    existing = result.scalar_one_or_none()

    expires = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=ttl_days) if remember else None

    if existing:
        merged = set(existing.scopes.split()) | set(scopes.split())
        existing.scopes = " ".join(sorted(merged))
        existing.remembered_at = datetime.now(timezone.utc).replace(tzinfo=None)
        existing.expires_at = expires
        await db.commit()
        return {"grant_id": existing.id, "scopes": existing.scopes, "remembered": remember}

    grant = OAuthConsentGrant(
        user_id=user_id,
        client_id=client_id,
        scopes=scopes,
        expires_at=expires,
    )
    db.add(grant)
    await db.commit()
    return {"grant_id": grant.id, "scopes": scopes, "remembered": remember}


async def list_grants(db: AsyncSession, user_id: str) -> list[dict]:
    """List all remembered consent grants for a user."""
    result = await db.execute(
        select(OAuthConsentGrant).where(OAuthConsentGrant.user_id == user_id)
    )
    grants = result.scalars().all()
    return [
        {
            "id": g.id,
            "client_id": g.client_id,
            "scopes": g.scopes,
            "remembered_at": g.remembered_at.isoformat() if g.remembered_at else None,
            "expires_at": g.expires_at.isoformat() if g.expires_at else None,
        }
        for g in grants
    ]


async def revoke_grant(db: AsyncSession, user_id: str, client_id: str) -> bool:
    """Revoke a remembered consent grant for a specific client."""
    result = await db.execute(
        delete(OAuthConsentGrant).where(
            OAuthConsentGrant.user_id == user_id,
            OAuthConsentGrant.client_id == client_id,
        )
    )
    await db.commit()
    return result.rowcount > 0
