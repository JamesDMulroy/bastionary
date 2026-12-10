"""Enterprise identity models for SSO, SCIM, and LDAP/AD integrations."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Table, Column, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


scim_group_members = Table(
    "scim_group_members",
    Base.metadata,
    Column("group_id", String(36), ForeignKey("scim_groups.id", ondelete="CASCADE"), primary_key=True),
    Column("user_id", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
)


class EnterpriseConnection(Base):
    __tablename__ = "enterprise_connections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    type: Mapped[str] = mapped_column(String(16), index=True)  # saml | oidc
    provider_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict)
    domains_json: Mapped[list] = mapped_column(JSON, default=list)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    sso_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    scim_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    scim_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    scim_last_rotated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class ScimGroup(Base):
    __tablename__ = "scim_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=True, index=True)
    connection_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("enterprise_connections.id", ondelete="CASCADE"), nullable=True, index=True)
    display_name: Mapped[str] = mapped_column(String(256))
    external_id: Mapped[str | None] = mapped_column(String(256), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    members: Mapped[list] = relationship(
        "User",
        secondary=scim_group_members,
        lazy="selectin",
    )


class LdapDirectoryConfig(Base):
    __tablename__ = "ldap_directory_configs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(128))
    vendor: Mapped[str] = mapped_column(String(32), default="ldap")  # ldap | active_directory
    host: Mapped[str] = mapped_column(String(255))
    port: Mapped[int] = mapped_column(Integer, default=389)
    use_ssl: Mapped[bool] = mapped_column(Boolean, default=False)
    start_tls: Mapped[bool] = mapped_column(Boolean, default=False)
    bind_dn: Mapped[str | None] = mapped_column(String(255), nullable=True)
    encrypted_bind_password: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    base_dn: Mapped[str] = mapped_column(String(255))
    user_search_base: Mapped[str | None] = mapped_column(String(255), nullable=True)
    user_filter: Mapped[str] = mapped_column(String(255), default="(uid={username})")
    attributes_json: Mapped[dict] = mapped_column(JSON, default=dict)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


