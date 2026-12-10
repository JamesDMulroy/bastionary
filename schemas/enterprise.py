"""Schemas for enterprise identity, SSO, SCIM, and LDAP operations."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EnterpriseCatalogListParams(BaseModel):
    type: str | None = Field(default=None, pattern="^(saml|oidc)?$")


class EnterpriseAdminOverviewParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)


class EnterpriseScimRotateTokenParams(BaseModel):
    connection_id: str = Field(..., min_length=1, max_length=36)


class EnterpriseConnectionCreateParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)
    name: str = Field(..., min_length=1, max_length=128)
    type: str = Field(..., pattern="^(saml|oidc)$")
    provider_key: str | None = Field(default=None, max_length=64)
    config: dict[str, Any] = Field(default_factory=dict)
    domains: list[str] = Field(default_factory=list)
    domain: str | None = Field(default=None, max_length=255)
    metadata_url: str | None = None
    issuer: str | None = None
    enabled: bool = True
    sso_enabled: bool = True
    scim_enabled: bool = False
    enforce_sso: bool | None = None


class EnterpriseConnectionUpdateParams(BaseModel):
    connection_id: str = Field(..., min_length=1, max_length=36)
    name: str | None = Field(default=None, min_length=1, max_length=128)
    type: str | None = Field(default=None, pattern="^(saml|oidc)$")
    provider_key: str | None = Field(default=None, max_length=64)
    config: dict[str, Any] | None = None
    domains: list[str] | None = None
    domain: str | None = Field(default=None, max_length=255)
    metadata_url: str | None = None
    issuer: str | None = None
    enabled: bool | None = None
    sso_enabled: bool | None = None
    scim_enabled: bool | None = None
    enforce_sso: bool | None = None


class EnterpriseConnectionGetParams(BaseModel):
    connection_id: str = Field(..., min_length=1, max_length=36)


class EnterpriseConnectionListParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)


class LdapConfigCreateParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)
    name: str = Field(..., min_length=1, max_length=128)
    vendor: str = Field(default="ldap", pattern="^(ldap|active_directory)$")
    host: str = Field(..., min_length=1, max_length=255)
    port: int = Field(default=389, ge=1, le=65535)
    use_ssl: bool = False
    start_tls: bool = False
    bind_dn: str | None = Field(default=None, max_length=255)
    bind_password: str | None = Field(default=None, max_length=512)
    base_dn: str = Field(..., min_length=1, max_length=255)
    user_search_base: str | None = Field(default=None, max_length=255)
    user_filter: str = Field(default="(uid={username})", min_length=1, max_length=255)
    attributes: dict[str, str] = Field(default_factory=dict)
    enabled: bool = True


class LdapConfigUpdateParams(BaseModel):
    config_id: str = Field(..., min_length=1, max_length=36)
    name: str | None = Field(default=None, min_length=1, max_length=128)
    vendor: str | None = Field(default=None, pattern="^(ldap|active_directory)$")
    host: str | None = Field(default=None, min_length=1, max_length=255)
    port: int | None = Field(default=None, ge=1, le=65535)
    use_ssl: bool | None = None
    start_tls: bool | None = None
    bind_dn: str | None = Field(default=None, max_length=255)
    bind_password: str | None = Field(default=None, max_length=512)
    base_dn: str | None = Field(default=None, min_length=1, max_length=255)
    user_search_base: str | None = Field(default=None, max_length=255)
    user_filter: str | None = Field(default=None, min_length=1, max_length=255)
    attributes: dict[str, str] | None = None
    enabled: bool | None = None


class LdapConfigGetParams(BaseModel):
    config_id: str = Field(..., min_length=1, max_length=36)


class LdapConfigListParams(BaseModel):
    org_id: str = Field(..., min_length=1, max_length=36)


class LdapTestParams(BaseModel):
    config_id: str = Field(..., min_length=1, max_length=36)


class LdapSyncParams(BaseModel):
    config_id: str = Field(..., min_length=1, max_length=36)
    limit: int = Field(default=25, ge=1, le=500)
    dry_run: bool = True


class AuthDiscoverParams(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)


class DomainMappingCreateParams(BaseModel):
    domain: str = Field(..., min_length=1, max_length=255)
    idp_type: str = Field(..., pattern="^(saml|oidc|oauth2)$")
    idp_config_id: str = Field(..., min_length=1, max_length=36)
    idp_metadata: dict[str, Any] = Field(default_factory=dict)


class DomainMappingDeleteParams(BaseModel):
    domain: str = Field(..., min_length=1, max_length=255)
