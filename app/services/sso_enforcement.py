"""SSO enforcement service — org-level SSO requirement checking and enforcement."""

import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from utils.errors import ForbiddenError, NotFoundError

logger = logging.getLogger("bastion.sso_enforcement")


async def _get_org(db: AsyncSession, org_id: str):
    from models.organization import Organization
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    return result.scalar_one_or_none()


async def _get_org_sso_config(db: AsyncSession, org_id: str) -> dict:
    """Return the SSO config dict from org metadata, or empty dict."""
    org = await _get_org(db, org_id)
    if not org:
        return {}
    meta = org.metadata_json or {}
    return meta.get("sso_config", {})


async def is_sso_required(db: AsyncSession, org_id: str) -> bool:
    """Return True if the organization has sso_required/enforce=True."""
    cfg = await _get_org_sso_config(db, org_id)
    return bool(cfg.get("enforce") or cfg.get("sso_required"))


async def get_idp_redirect_url(db: AsyncSession, org_id: str) -> str | None:
    """Return the IdP login URL configured for this org, if any."""
    cfg = await _get_org_sso_config(db, org_id)
    return cfg.get("idp_login_url") or cfg.get("sso_url")


async def enforce_sso_on_login(db: AsyncSession, email: str, org_id: str) -> None:
    """
    If the org requires SSO and the user is trying password login, raise 403
    with a redirect_to pointing at the IdP URL.
    """
    if not await is_sso_required(db, org_id):
        return
    redirect_to = await get_idp_redirect_url(db, org_id)
    msg = "Password login is disabled for this organization. Please use SSO."
    if redirect_to:
        msg += f" Redirect to: {redirect_to}"
    raise ForbiddenError(msg)


async def set_sso_enforcement(db: AsyncSession, org_id: str, require_sso: bool) -> dict:
    """Enable or disable SSO enforcement for an org. Org must have SSO configured."""
    from models.organization import Organization
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)
    meta = org.metadata_json or {}
    sso_cfg = meta.get("sso_config", {})
    if not sso_cfg:
        raise ForbiddenError("Organization has no SSO configuration. Set up SSO first.")
    sso_cfg["enforce"] = require_sso
    meta["sso_config"] = sso_cfg
    org.metadata_json = meta
    await db.flush()
    return {"org_id": org_id, "sso_required": require_sso}


async def get_sso_status(db: AsyncSession, org_id: str) -> dict:
    """Return SSO configuration and enforcement status for an org."""
    cfg = await _get_org_sso_config(db, org_id)
    if not cfg:
        return {"org_id": org_id, "sso_configured": False, "sso_required": False}
    return {
        "org_id": org_id,
        "sso_configured": True,
        "sso_required": bool(cfg.get("enforce") or cfg.get("sso_required")),
        "provider": cfg.get("provider"),
        "idp_login_url": cfg.get("idp_login_url") or cfg.get("sso_url"),
        "allowed_domains": cfg.get("allowed_domains", []),
    }
