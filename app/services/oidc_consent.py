"""OAuth / OIDC consent grant management.

Tracks which scopes a user has granted to which OIDC client, with optional
"remember my decision" persistence and expiry.
"""

from datetime import datetime, timezone, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.oidc_consent import OidcConsentGrant


# ── Serialisation ─────────────────────────────────────────────────────────────

def _grant_to_dict(grant: OidcConsentGrant) -> dict:
    return {
        "id": grant.id,
        "user_id": grant.user_id,
        "client_id": grant.client_id,
        "scopes": grant.scopes.split() if grant.scopes else [],
        "remembered": grant.remembered,
        "remembered_at": grant.remembered_at.isoformat() if grant.remembered_at else None,
        "expires_at": grant.expires_at.isoformat() if grant.expires_at else None,
        "updated_at": grant.updated_at.isoformat() if grant.updated_at else None,
        "active": _grant_is_active(grant),
    }


def _grant_is_active(grant: OidcConsentGrant) -> bool:
    if not grant.expires_at:
        return True
    return datetime.now(timezone.utc) < grant.expires_at.replace(tzinfo=timezone.utc)


# ── Consent prompt helpers ────────────────────────────────────────────────────

SCOPE_DESCRIPTIONS: dict[str, str] = {
    "openid": "Verify your identity",
    "email": "Read your email address",
    "profile": "Read your name and basic profile",
    "offline_access": "Keep access when you're not signed in (refresh token)",
    "phone": "Read your phone number",
    "address": "Read your postal address",
}


def build_consent_prompt(
    client_id: str,
    client_name: str,
    requested_scopes: list[str],
    previously_granted: OidcConsentGrant | None,
) -> dict:
    """Build the data structure the consent UI needs to render."""
    already_approved = set(previously_granted.scopes.split()) if previously_granted else set()
    new_scopes = [s for s in requested_scopes if s not in already_approved]

    return {
        "client_id": client_id,
        "client_name": client_name,
        "requested_scopes": [
            {
                "scope": s,
                "description": SCOPE_DESCRIPTIONS.get(s, s),
                "already_granted": s in already_approved,
            }
            for s in requested_scopes
        ],
        "new_scopes": new_scopes,
        "all_previously_approved": len(new_scopes) == 0,
        "has_existing_grant": previously_granted is not None,
    }


# ── Service functions ─────────────────────────────────────────────────────────

async def get_consent_prompt(
    db: AsyncSession,
    user_id: str,
    client_id: str,
    client_name: str,
    requested_scopes: list[str],
) -> dict:
    """Return consent prompt data, including whether there's an existing remembered grant."""
    existing = await _find_active_grant(db, user_id, client_id)
    return build_consent_prompt(client_id, client_name, requested_scopes, existing)


async def approve_consent(
    db: AsyncSession,
    user_id: str,
    client_id: str,
    approved_scopes: list[str],
    remember: bool = True,
    ttl_days: int | None = None,
) -> dict:
    """Record or update a consent grant. Upsert: one grant row per (user, client)."""
    existing = await _find_active_grant(db, user_id, client_id)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    expires_at = None
    if remember and ttl_days:
        expires_at = now + timedelta(days=ttl_days)

    if existing:
        # Merge scopes — add newly approved, keep already-approved
        all_scopes = set(existing.scopes.split()) | set(approved_scopes)
        existing.scopes = " ".join(sorted(all_scopes))
        existing.remembered = remember
        existing.expires_at = expires_at
        existing.updated_at = now
        await db.flush()
        await db.refresh(existing)
        return _grant_to_dict(existing)
    else:
        grant = OidcConsentGrant(
            user_id=user_id,
            client_id=client_id,
            scopes=" ".join(sorted(set(approved_scopes))),
            remembered=remember,
            remembered_at=now,
            expires_at=expires_at,
        )
        db.add(grant)
        await db.flush()
        await db.refresh(grant)
        return _grant_to_dict(grant)


async def list_consent_grants(db: AsyncSession, user_id: str) -> list[dict]:
    """List all non-expired consent grants for a user."""
    result = await db.execute(
        select(OidcConsentGrant)
        .where(OidcConsentGrant.user_id == user_id)
        .order_by(OidcConsentGrant.remembered_at.desc())
    )
    grants = result.scalars().all()
    # Filter expired grants out of the listing
    return [_grant_to_dict(g) for g in grants if _grant_is_active(g)]


async def revoke_consent_grant(db: AsyncSession, user_id: str, client_id: str) -> bool:
    """Revoke (delete) the consent grant for a specific client."""
    result = await db.execute(
        select(OidcConsentGrant).where(
            OidcConsentGrant.user_id == user_id,
            OidcConsentGrant.client_id == client_id,
        )
    )
    grant = result.scalar_one_or_none()
    if not grant:
        return False
    await db.delete(grant)
    await db.flush()
    return True


async def check_existing_grant(
    db: AsyncSession, user_id: str, client_id: str, required_scopes: list[str]
) -> dict:
    """Check whether a remembered grant already covers the required scopes.

    Returns {"skip_consent": bool, "grant": dict | None}.
    Used by the OIDC authorize flow to bypass the consent screen when possible.
    """
    grant = await _find_active_grant(db, user_id, client_id)
    if not grant:
        return {"skip_consent": False, "grant": None}

    granted_scopes = set(grant.scopes.split())
    all_covered = all(s in granted_scopes for s in required_scopes)
    return {
        "skip_consent": all_covered and grant.remembered,
        "grant": _grant_to_dict(grant),
    }


# ── Internal helpers ──────────────────────────────────────────────────────────

async def _find_active_grant(
    db: AsyncSession, user_id: str, client_id: str
) -> OidcConsentGrant | None:
    result = await db.execute(
        select(OidcConsentGrant).where(
            OidcConsentGrant.user_id == user_id,
            OidcConsentGrant.client_id == client_id,
        )
    )
    grant = result.scalar_one_or_none()
    if grant and not _grant_is_active(grant):
        # Expired — clean it up
        await db.delete(grant)
        await db.flush()
        return None
    return grant
