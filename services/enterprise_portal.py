"""Enterprise admin portal service for self-serve SSO and login-page setup."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.organization import Organization, OrganizationDomain
from services import enterprise_connections as connection_svc
from services import managed_login as managed_login_svc
from services.branding import branding_to_dict, get_or_create_branding, update_branding
from services.saml_catalog import build_preset_config, list_presets
from utils.errors import NotFoundError


async def _get_org(db: AsyncSession, org_id: str) -> Organization:
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)
    return org


async def get_portal_overview(db: AsyncSession, org_id: str) -> dict:
    org = await _get_org(db, org_id)
    branding = await get_or_create_branding(db, org_id)
    connections = await connection_svc.list_connections(db, org_id)
    domain_rows = await db.execute(
        select(OrganizationDomain).where(OrganizationDomain.org_id == org_id).order_by(OrganizationDomain.created_at.desc())
    )
    domains = [
        {
            "id": d.id,
            "domain": d.domain,
            "verified": d.verified,
            "verified_at": d.verified_at.isoformat() if d.verified_at else None,
        }
        for d in domain_rows.scalars().all()
    ]
    checklist = {
        "has_verified_domain": any(d["verified"] for d in domains),
        "has_enterprise_connection": any(c.get("enabled", True) for c in connections),
        "saml_catalog_available": True,
    }
    return {
        "organization": {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "domain": org.domain,
            "is_active": org.is_active,
        },
        "branding": branding_to_dict(branding),
        "connections": connections,
        "domains": domains,
        "saml_presets": list_presets(),
        "checklist": checklist,
    }


async def update_portal_branding(db: AsyncSession, org_id: str, updates: dict) -> dict:
    branding = await update_branding(db, org_id, updates)
    return branding_to_dict(branding)


async def configure_saml_connection_from_preset(
    db: AsyncSession,
    org_id: str,
    name: str,
    preset_key: str,
    variables: dict | None = None,
    overrides: dict | None = None,
) -> dict:
    await _get_org(db, org_id)
    config = build_preset_config(preset_key, variables=variables, overrides=overrides)
    return await connection_svc.create_connection(db, org_id=org_id, name=name, type="saml", config=config)


async def get_managed_login_page(db: AsyncSession, app_id: str) -> dict:
    page, app = await managed_login_svc.get_or_create_page(db, app_id)
    return managed_login_svc.page_to_dict(page, app)


async def update_managed_login_page(db: AsyncSession, app_id: str, updates: dict) -> dict:
    return await managed_login_svc.update_page(db, app_id, updates)
