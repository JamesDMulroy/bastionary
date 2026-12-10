"""Enterprise SSO connection management, IdP catalog, and admin portal helpers."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.domain_idp import DomainIdpMapping
from models.enterprise import EnterpriseConnection, LdapDirectoryConfig
from models.organization import Organization
from utils.errors import NotFoundError, ValidationError
from utils.security import hash_token


VALID_TYPES = {"saml", "oidc"}

IDP_CATALOG: list[dict[str, Any]] = [
    {
        "provider_key": "okta",
        "type": "saml",
        "label": "Okta SAML",
        "config_template": {
            "metadata_url": "https://example.okta.com/app/<app-id>/sso/saml/metadata",
            "acs_binding": "urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST",
            "nameid_format": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
        },
        "docs_hint": "Paste the Okta metadata URL and assign your Bastionary ACS URL as the app callback.",
    },
    {
        "provider_key": "azure_ad",
        "type": "saml",
        "label": "Microsoft Entra ID / Azure AD",
        "config_template": {
            "metadata_url": "https://login.microsoftonline.com/<tenant-id>/federationmetadata/2007-06/federationmetadata.xml",
            "nameid_format": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
        },
        "docs_hint": "Use the federation metadata XML and map NameID/email claims.",
    },
    {
        "provider_key": "onelogin",
        "type": "saml",
        "label": "OneLogin SAML",
        "config_template": {
            "metadata_url": "https://app.onelogin.com/saml/metadata/<app-id>",
            "nameid_format": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
        },
        "docs_hint": "Use the OneLogin metadata endpoint and X.509 certificate for verification.",
    },
    {
        "provider_key": "keycloak",
        "type": "saml",
        "label": "Keycloak SAML",
        "config_template": {
            "metadata_url": "https://keycloak.example/realms/<realm>/protocol/saml/descriptor",
            "nameid_format": "urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress",
        },
        "docs_hint": "Use the realm descriptor URL and map groups if you want role sync.",
    },
    {
        "provider_key": "okta_oidc",
        "type": "oidc",
        "label": "Okta OIDC",
        "config_template": {
            "issuer": "https://example.okta.com/oauth2/default",
            "client_id": "",
            "client_secret": "",
        },
        "docs_hint": "Use the Okta issuer URL and the app's client credentials.",
    },
    {
        "provider_key": "entra_oidc",
        "type": "oidc",
        "label": "Microsoft Entra ID OIDC",
        "config_template": {
            "issuer": "https://login.microsoftonline.com/<tenant-id>/v2.0",
            "client_id": "",
            "client_secret": "",
        },
        "docs_hint": "Use the tenant v2 issuer and confidential client credentials.",
    },
]


@dataclass(slots=True)
class ScimTokenContext:
    org_id: str
    connection_id: str


def list_idp_catalog(type_filter: str | None = None) -> list[dict[str, Any]]:
    if type_filter and type_filter not in VALID_TYPES:
        raise ValidationError(f"type must be one of: {', '.join(sorted(VALID_TYPES))}")
    items = [item for item in IDP_CATALOG if not type_filter or item["type"] == type_filter]
    return items


def _normalize_domains(domains: list[str] | None = None, domain: str | None = None) -> list[str]:
    values = set()
    for value in (domains or []):
        value = (value or "").strip().lower()
        if value:
            values.add(value)
    if domain:
        value = domain.strip().lower()
        if value:
            values.add(value)
    return sorted(values)


def _apply_catalog_defaults(connection_type: str, provider_key: str | None, config: dict[str, Any]) -> dict[str, Any]:
    if not provider_key:
        return dict(config)
    for item in IDP_CATALOG:
        if item["provider_key"] == provider_key:
            if item["type"] != connection_type:
                raise ValidationError(f"provider '{provider_key}' does not match type '{connection_type}'")
            merged = dict(item["config_template"])
            merged.update(config)
            return merged
    raise ValidationError(f"unknown provider_key '{provider_key}'")


def _connection_redirect_url(connection: EnterpriseConnection) -> str | None:
    config = connection.config_json or {}
    return (
        config.get("idp_login_url")
        or config.get("sso_url")
        or config.get("metadata_url")
        or config.get("issuer")
        or config.get("discovery_url")
    )


def _serialize(conn: EnterpriseConnection, include_secrets: bool = False) -> dict[str, Any]:
    config = dict(conn.config_json or {})
    if not include_secrets and config.get("client_secret"):
        config["client_secret"] = "***"
    return {
        "id": conn.id,
        "org_id": conn.org_id,
        "name": conn.name,
        "type": conn.type,
        "provider_key": conn.provider_key,
        "config": config,
        "domains": list(conn.domains_json or []),
        "enabled": conn.enabled,
        "sso_enabled": conn.sso_enabled,
        "scim_enabled": conn.scim_enabled,
        "scim_token_configured": bool(conn.scim_token_hash),
        "scim_last_rotated_at": conn.scim_last_rotated_at.isoformat() if conn.scim_last_rotated_at else None,
        "created_at": conn.created_at.isoformat() if conn.created_at else None,
        "updated_at": conn.updated_at.isoformat() if conn.updated_at else None,
    }


async def _get_org(db: AsyncSession, org_id: str) -> Organization:
    result = await db.execute(select(Organization).where(Organization.id == org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise NotFoundError("Organization", org_id)
    return org


async def _get_connection(db: AsyncSession, connection_id: str) -> EnterpriseConnection:
    result = await db.execute(select(EnterpriseConnection).where(EnterpriseConnection.id == connection_id))
    conn = result.scalar_one_or_none()
    if not conn:
        raise NotFoundError("EnterpriseConnection", connection_id)
    return conn


async def _sync_domain_mappings(db: AsyncSession, conn: EnterpriseConnection) -> None:
    current_domains = set(conn.domains_json or [])
    result = await db.execute(
        select(DomainIdpMapping).where(
            DomainIdpMapping.idp_config_id == conn.id,
            DomainIdpMapping.idp_type == conn.type,
        )
    )
    existing = list(result.scalars().all())
    existing_by_domain = {item.domain: item for item in existing}

    for domain in list(existing_by_domain):
        if domain not in current_domains:
            await db.delete(existing_by_domain[domain])

    for domain in current_domains:
        payload = {
            "connection_id": conn.id,
            "provider_key": conn.provider_key,
            "redirect_url": _connection_redirect_url(conn),
            "org_id": conn.org_id,
        }
        mapping = existing_by_domain.get(domain)
        if mapping:
            mapping.enabled = conn.enabled and conn.sso_enabled
            mapping.idp_metadata = payload
        else:
            db.add(
                DomainIdpMapping(
                    domain=domain,
                    idp_type=conn.type,
                    idp_config_id=conn.id,
                    idp_metadata=payload,
                    enabled=conn.enabled and conn.sso_enabled,
                )
            )


async def _sync_org_sso_config(
    db: AsyncSession,
    conn: EnterpriseConnection,
    enforce_sso: bool | None = None,
) -> None:
    org = await _get_org(db, conn.org_id)
    meta = dict(org.metadata_json or {})
    existing = dict(meta.get("sso_config", {}))
    config = dict(conn.config_json or {})
    updated = {
        "provider": conn.type,
        "connection_id": conn.id,
        "provider_key": conn.provider_key,
        "enforce": bool(enforce_sso) if enforce_sso is not None else bool(existing.get("enforce", False)),
        "allowed_domains": list(conn.domains_json or []),
        "idp_metadata_url": config.get("metadata_url") or config.get("idp_metadata_url") or "",
        "client_id": config.get("client_id") or "",
        "issuer": config.get("issuer") or "",
        "idp_login_url": _connection_redirect_url(conn) or "",
        "updated_at": datetime.now(timezone.utc).replace(tzinfo=None).isoformat(),
    }
    updated["created_at"] = existing.get("created_at", updated["updated_at"])
    meta["sso_config"] = updated
    org.metadata_json = meta


async def create_connection(
    db: AsyncSession,
    org_id: str,
    name: str,
    type: str,
    config: dict[str, Any] | None = None,
    *,
    provider_key: str | None = None,
    domains: list[str] | None = None,
    domain: str | None = None,
    enabled: bool = True,
    sso_enabled: bool = True,
    scim_enabled: bool = False,
    enforce_sso: bool | None = None,
) -> dict[str, Any]:
    if type not in VALID_TYPES:
        raise ValidationError(f"type must be one of: {', '.join(sorted(VALID_TYPES))}")
    await _get_org(db, org_id)

    normalized_domains = _normalize_domains(domains, domain)
    merged_config = _apply_catalog_defaults(type, provider_key, config or {})

    conn = EnterpriseConnection(
        org_id=org_id,
        name=name,
        type=type,
        provider_key=provider_key,
        config_json=merged_config,
        domains_json=normalized_domains,
        enabled=enabled,
        sso_enabled=sso_enabled,
        scim_enabled=scim_enabled,
    )
    db.add(conn)
    await db.flush()

    await _sync_domain_mappings(db, conn)
    await _sync_org_sso_config(db, conn, enforce_sso=enforce_sso)
    await db.flush()
    await db.refresh(conn)
    return _serialize(conn)


async def list_connections(db: AsyncSession, org_id: str) -> list[dict[str, Any]]:
    result = await db.execute(
        select(EnterpriseConnection)
        .where(EnterpriseConnection.org_id == org_id)
        .order_by(EnterpriseConnection.created_at.desc())
    )
    return [_serialize(item) for item in result.scalars().all()]


async def get_connection(db: AsyncSession, connection_id: str) -> dict[str, Any]:
    return _serialize(await _get_connection(db, connection_id))


async def update_connection(db: AsyncSession, connection_id: str, updates: dict[str, Any]) -> dict[str, Any]:
    conn = await _get_connection(db, connection_id)

    if "type" in updates and updates["type"] is not None:
        if updates["type"] not in VALID_TYPES:
            raise ValidationError(f"type must be one of: {', '.join(sorted(VALID_TYPES))}")
        conn.type = updates["type"]
    if "name" in updates and updates["name"] is not None:
        conn.name = updates["name"]
    if "provider_key" in updates and updates["provider_key"] is not None:
        conn.provider_key = updates["provider_key"]
    if "enabled" in updates and updates["enabled"] is not None:
        conn.enabled = bool(updates["enabled"])
    if "sso_enabled" in updates and updates["sso_enabled"] is not None:
        conn.sso_enabled = bool(updates["sso_enabled"])
    if "scim_enabled" in updates and updates["scim_enabled"] is not None:
        conn.scim_enabled = bool(updates["scim_enabled"])

    domains_supplied = "domains" in updates or "domain" in updates
    if domains_supplied:
        conn.domains_json = _normalize_domains(updates.get("domains"), updates.get("domain"))

    if "config" in updates and updates["config"] is not None:
        conn.config_json = _apply_catalog_defaults(conn.type, conn.provider_key, updates["config"])
    elif any(k in updates for k in ("metadata_url", "issuer")):
        config = dict(conn.config_json or {})
        if updates.get("metadata_url") is not None:
            config["metadata_url"] = updates["metadata_url"]
        if updates.get("issuer") is not None:
            config["issuer"] = updates["issuer"]
        conn.config_json = _apply_catalog_defaults(conn.type, conn.provider_key, config)

    await _sync_domain_mappings(db, conn)
    await _sync_org_sso_config(db, conn, enforce_sso=updates.get("enforce_sso"))
    await db.flush()
    await db.refresh(conn)
    return _serialize(conn)


async def delete_connection(db: AsyncSession, connection_id: str) -> dict[str, Any]:
    conn = await _get_connection(db, connection_id)

    result = await db.execute(
        select(DomainIdpMapping).where(
            DomainIdpMapping.idp_config_id == conn.id,
            DomainIdpMapping.idp_type == conn.type,
        )
    )
    for mapping in result.scalars().all():
        await db.delete(mapping)

    org = await _get_org(db, conn.org_id)
    meta = dict(org.metadata_json or {})
    if meta.get("sso_config", {}).get("connection_id") == conn.id:
        meta.pop("sso_config", None)
        org.metadata_json = meta

    await db.delete(conn)
    await db.flush()
    return {"deleted": True, "id": connection_id}


async def test_connection(db: AsyncSession, connection_id: str) -> dict[str, Any]:
    conn = await _get_connection(db, connection_id)
    config = conn.config_json or {}
    if conn.type == "saml":
        url = config.get("metadata_url") or config.get("idp_metadata_url")
    else:
        url = config.get("discovery_url") or config.get("issuer")
        if url and not url.endswith("/.well-known/openid-configuration"):
            url = url.rstrip("/") + "/.well-known/openid-configuration"

    if not url:
        return {"reachable": False, "error": "No metadata or discovery URL configured", "connection_id": conn.id}

    # SSRF guard (security audit): this fetches an OPERATOR-SUPPLIED URL. Validate it
    # against the SSRF allowlist (blocks loopback/private/link-local/cloud-metadata),
    # use the DNS-pinned client (closes rebinding/TOCTOU), and do NOT follow redirects
    # (a public host could 302 → an internal target). Do NOT echo the response body to
    # the caller — that turned this into an internal-response-exfil oracle.
    from utils.ssrf import validate_outbound_url, pinned_async_client
    ssrf_errors = validate_outbound_url(url, require_https=False)
    if ssrf_errors:
        return {"reachable": False, "error": "; ".join(ssrf_errors), "url": url, "connection_id": conn.id}

    try:
        async with pinned_async_client(url, timeout=10.0, follow_redirects=False) as client:
            resp = await client.get(url)
            return {
                "reachable": resp.status_code < 400,
                "status_code": resp.status_code,
                "url": url,
                "connection_id": conn.id,
            }
    except Exception as exc:
        return {"reachable": False, "error": str(exc), "url": url, "connection_id": conn.id}


async def rotate_scim_token(db: AsyncSession, connection_id: str) -> dict[str, Any]:
    conn = await _get_connection(db, connection_id)
    raw_token = f"bscim_{conn.id}_{secrets.token_urlsafe(32)}"
    conn.scim_token_hash = hash_token(raw_token)
    conn.scim_enabled = True
    conn.scim_last_rotated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    await db.flush()
    return {
        "connection_id": conn.id,
        "scim_enabled": True,
        "token": raw_token,
        "endpoint": "/api/scim/v2",
    }


async def get_connection_for_scim_token(db: AsyncSession, token: str) -> ScimTokenContext | None:
    token_hash = hash_token(token)
    result = await db.execute(
        select(EnterpriseConnection).where(
            EnterpriseConnection.scim_token_hash == token_hash,
            EnterpriseConnection.enabled.is_(True),
            EnterpriseConnection.scim_enabled.is_(True),
        )
    )
    conn = result.scalar_one_or_none()
    if not conn:
        return None
    return ScimTokenContext(org_id=conn.org_id, connection_id=conn.id)


async def get_admin_portal_overview(db: AsyncSession, org_id: str) -> dict[str, Any]:
    org = await _get_org(db, org_id)
    connections = await list_connections(db, org_id)
    ldap_result = await db.execute(
        select(LdapDirectoryConfig)
        .where(LdapDirectoryConfig.org_id == org_id)
        .order_by(LdapDirectoryConfig.created_at.desc())
    )
    ldap_configs = ldap_result.scalars().all()
    domain_result = await db.execute(
        select(DomainIdpMapping)
        .where(DomainIdpMapping.idp_metadata["org_id"].as_string() == org_id)  # type: ignore[index]
    )
    domain_mappings = [
        {
            "domain": item.domain,
            "idp_type": item.idp_type,
            "idp_config_id": item.idp_config_id,
            "enabled": item.enabled,
            "idp_metadata": item.idp_metadata,
        }
        for item in domain_result.scalars().all()
    ]
    return {
        "org": {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "is_active": org.is_active,
        },
        "sso": dict((org.metadata_json or {}).get("sso_config", {})),
        "connections": connections,
        "catalog": list_idp_catalog(),
        "domains": domain_mappings,
        "ldap": [
            {
                "id": cfg.id,
                "name": cfg.name,
                "vendor": cfg.vendor,
                "host": cfg.host,
                "port": cfg.port,
                "use_ssl": cfg.use_ssl,
                "start_tls": cfg.start_tls,
                "base_dn": cfg.base_dn,
                "enabled": cfg.enabled,
                "created_at": cfg.created_at.isoformat() if cfg.created_at else None,
            }
            for cfg in ldap_configs
        ],
    }


async def resolve_sso_policy_for_email(db: AsyncSession, email: str) -> dict[str, Any]:
    from services.home_realm import discover

    discovery = await discover(db, email)
    if discovery.get("idp_type") == "password":
        return {
            "require_sso": False,
            "redirect_url": None,
            "message": discovery.get("message"),
            "org_id": None,
            "connection_id": None,
        }

    org = await _get_org(db, discovery["org_id"])
    sso_config = dict((org.metadata_json or {}).get("sso_config", {}))
    require_sso = bool(sso_config.get("enforce"))
    return {
        "require_sso": require_sso,
        "redirect_url": discovery.get("login_url"),
        "message": discovery.get("message"),
        "org_id": discovery.get("org_id"),
        "connection_id": discovery.get("idp_config_id"),
        "provider": discovery.get("provider_key") or discovery.get("idp_type"),
    }
