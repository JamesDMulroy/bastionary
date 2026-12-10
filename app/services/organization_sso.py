"""Organization SSO service — manage and enforce SSO configuration per org.

SSO configuration is stored in organization.metadata_json["sso_config"] as:
    {
        "provider": "saml" | "oidc" | "google" | "github",
        "enforce": bool,          # if true, users must authenticate via SSO
        "allowed_domains": [...], # email domains that must use SSO
        "idp_metadata_url": str,  # SAML IdP metadata URL (optional)
        "client_id": str,         # OIDC client ID (optional)
        "created_at": str,
        "updated_at": str,
    }
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.organization import Organization
from utils.errors import NotFoundError, ValidationError

logger = logging.getLogger("bastion.organization_sso")

VALID_PROVIDERS = {"saml", "oidc", "google", "github", "microsoft"}


async def get_sso_config(db: AsyncSession, org_id: str) -> dict | None:
    """Return the SSO config for *org_id*, or None if not configured."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)
    meta = org.metadata_json or {}
    return meta.get("sso_config")


async def set_sso_config(
    db: AsyncSession,
    org_id: str,
    provider: str,
    enforce: bool = False,
    allowed_domains: list[str] | None = None,
    idp_metadata_url: str | None = None,
    client_id: str | None = None,
) -> dict:
    """Create or replace the SSO configuration for *org_id*."""
    provider = provider.lower()
    if provider not in VALID_PROVIDERS:
        raise ValidationError(f"provider must be one of {sorted(VALID_PROVIDERS)}")

    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)

    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
    meta = org.metadata_json or {}
    existing = meta.get("sso_config", {})

    meta["sso_config"] = {
        "provider": provider,
        "enforce": enforce,
        "allowed_domains": allowed_domains or [],
        "idp_metadata_url": idp_metadata_url or "",
        "client_id": client_id or "",
        "created_at": existing.get("created_at", now),
        "updated_at": now,
    }
    org.metadata_json = meta
    await db.flush()

    logger.info("org_sso_configured org_id=%s provider=%s enforce=%s", org_id, provider, enforce)
    return meta["sso_config"]


async def remove_sso_config(db: AsyncSession, org_id: str) -> dict:
    """Remove the SSO configuration for *org_id*."""
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)

    meta = org.metadata_json or {}
    had_config = "sso_config" in meta
    meta.pop("sso_config", None)
    org.metadata_json = meta
    await db.flush()

    return {"removed": had_config, "org_id": org_id}


async def is_sso_required(db: AsyncSession, org_id: str, user_email: str) -> bool:
    """Return True if SSO is enforced for *user_email* in *org_id*.

    Enforcement applies when:
    - SSO is configured and enforce=True, AND
    - either no allowed_domains are specified (enforce for all), OR
    - the user's email domain matches one of the allowed_domains.
    """
    try:
        config = await get_sso_config(db, org_id)
    except NotFoundError:
        return False

    if not config or not config.get("enforce"):
        return False

    allowed = config.get("allowed_domains", [])
    if not allowed:
        return True  # enforce for everyone in org

    email_domain = user_email.split("@")[-1].lower() if "@" in user_email else ""
    return email_domain in [d.lower() for d in allowed]


async def get_user_roles_via_sso(db: AsyncSession, org_id: str, user_id: str) -> list[str]:
    """Return the roles associated with *user_id* within *org_id* via SSO config.

    Reads from organization.metadata_json["members"] map which stores
    ``{user_id: {"role": ...}}`` entries added during SAML/OIDC JIT provisioning.
    """
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        return []

    meta = org.metadata_json or {}
    member_map: dict = meta.get("member_roles", {})
    entry = member_map.get(user_id)
    if not entry:
        return []

    roles = entry if isinstance(entry, list) else [entry.get("role", "member")]
    return [r for r in roles if r]
