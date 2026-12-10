"""Home realm discovery backed by verified domain-to-IdP mappings."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.domain_idp import DomainIdpMapping
from models.enterprise import EnterpriseConnection
from utils.errors import ConflictError, NotFoundError, ValidationError


VALID_TYPES = {"saml", "oidc", "oauth2"}


def _extract_domain(email: str) -> str:
    value = email.strip().lower()
    if "@" not in value:
        raise ValidationError("Invalid email address")
    _, domain = value.rsplit("@", 1)
    if not domain or "." not in domain:
        raise ValidationError("Invalid email domain")
    return domain


async def discover(db: AsyncSession, email: str) -> dict:
    domain = _extract_domain(email)
    result = await db.execute(select(DomainIdpMapping).where(DomainIdpMapping.enabled.is_(True)))
    mappings = list(result.scalars().all())
    mappings.sort(key=lambda item: len(item.domain), reverse=True)

    match = next(
        (item for item in mappings if domain == item.domain or domain.endswith("." + item.domain)),
        None,
    )
    if not match:
        return {
            "domain": domain,
            "idp_type": "password",
            "idp_config_id": None,
            "org_id": None,
            "provider_key": None,
            "login_url": None,
            "idp_metadata": {},
            "message": "No IdP mapping found; use standard email/password login.",
        }

    connection = None
    if match.idp_type in {"saml", "oidc"}:
        conn_result = await db.execute(select(EnterpriseConnection).where(EnterpriseConnection.id == match.idp_config_id))
        connection = conn_result.scalar_one_or_none()

    metadata = dict(match.idp_metadata or {})
    config = dict(connection.config_json or {}) if connection else {}
    login_url = (
        metadata.get("redirect_url")
        or config.get("idp_login_url")
        or config.get("sso_url")
        or config.get("metadata_url")
        or config.get("issuer")
        or config.get("discovery_url")
    )
    provider_key = metadata.get("provider_key") or getattr(connection, "provider_key", None)
    org_id = metadata.get("org_id") or getattr(connection, "org_id", None)

    return {
        "domain": domain,
        "idp_type": match.idp_type,
        "idp_config_id": match.idp_config_id,
        "org_id": org_id,
        "provider_key": provider_key,
        "login_url": login_url,
        "idp_metadata": metadata,
        "message": f"Use {match.idp_type.upper()} login for this domain.",
    }


async def create_mapping(
    db: AsyncSession,
    domain: str,
    idp_type: str,
    idp_config_id: str,
    idp_metadata: dict | None = None,
) -> dict:
    domain = domain.strip().lower()
    if not domain or "." not in domain:
        raise ValidationError("Invalid domain")
    if idp_type not in VALID_TYPES:
        raise ValidationError(f"idp_type must be one of: {', '.join(sorted(VALID_TYPES))}")

    existing = await db.execute(select(DomainIdpMapping).where(DomainIdpMapping.domain == domain))
    if existing.scalar_one_or_none():
        raise ConflictError(f"A mapping for domain '{domain}' already exists")

    mapping = DomainIdpMapping(
        domain=domain,
        idp_type=idp_type,
        idp_config_id=idp_config_id,
        idp_metadata=idp_metadata or {},
        enabled=True,
    )
    db.add(mapping)
    await db.flush()
    await db.refresh(mapping)
    return _mapping_to_dict(mapping)


async def list_mappings(db: AsyncSession) -> list[dict]:
    result = await db.execute(select(DomainIdpMapping).order_by(DomainIdpMapping.domain.asc()))
    return [_mapping_to_dict(item) for item in result.scalars().all()]


async def delete_mapping(db: AsyncSession, domain: str) -> dict:
    value = domain.strip().lower()
    result = await db.execute(select(DomainIdpMapping).where(DomainIdpMapping.domain == value))
    mapping = result.scalar_one_or_none()
    if not mapping:
        raise NotFoundError("Domain mapping", value)
    await db.delete(mapping)
    await db.flush()
    return {"deleted": value}


def _mapping_to_dict(mapping: DomainIdpMapping) -> dict:
    return {
        "id": mapping.id,
        "domain": mapping.domain,
        "idp_type": mapping.idp_type,
        "idp_config_id": mapping.idp_config_id,
        "idp_metadata": mapping.idp_metadata,
        "enabled": mapping.enabled,
        "created_at": mapping.created_at.isoformat() if mapping.created_at else None,
        "updated_at": mapping.updated_at.isoformat() if mapping.updated_at else None,
    }
