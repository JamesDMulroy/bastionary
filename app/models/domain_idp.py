"""DomainIdpMapping model — maps email domains to IdP configurations for Home Realm Discovery."""

import uuid
from datetime import datetime

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column


class DomainIdpMapping(Base):
    """Maps an email domain (e.g. 'company.com') to an IdP type and config ID.

    idp_type: 'saml' | 'oidc' | 'oauth2'
    idp_config_id: foreign key into saml_configurations or oidc_clients, stored as a plain
                   string so this table has no hard FK dependency on either provider table.
    idp_metadata: optional extra hints returned to the client (e.g. login_url hint).
    """
    __tablename__ = "domain_idp_mappings"
    __table_args__ = (UniqueConstraint("domain", name="uq_domain_idp_domain"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    domain: Mapped[str] = mapped_column(String(255), index=True)          # e.g. "company.com"
    idp_type: Mapped[str] = mapped_column(String(32))                     # saml | oidc | oauth2
    idp_config_id: Mapped[str] = mapped_column(String(36))                # ID in the relevant config table
    idp_metadata: Mapped[dict] = mapped_column(JSON, default=dict)        # extra client hints
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
