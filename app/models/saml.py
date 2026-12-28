"""SAML 2.0 SSO configuration model — per-app IdP/SP settings."""

import uuid
from datetime import datetime

from database import Base
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship


class SAMLConfiguration(Base):
    __tablename__ = "saml_configurations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    app_id: Mapped[str] = mapped_column(String(36), ForeignKey("apps.id"), unique=True, index=True)

    # Identity Provider settings
    idp_entity_id: Mapped[str] = mapped_column(String(512))
    idp_sso_url: Mapped[str] = mapped_column(String(1024))
    idp_slo_url: Mapped[str] = mapped_column(String(1024), default="")
    idp_certificate: Mapped[str] = mapped_column(Text, default="")  # PEM-encoded X.509

    # Service Provider settings
    sp_entity_id: Mapped[str] = mapped_column(String(512))
    sp_acs_url: Mapped[str] = mapped_column(String(1024))
    sp_slo_url: Mapped[str] = mapped_column(String(1024), default="")

    # Attribute mapping: {user_field: saml_attribute_name}
    attribute_mapping: Mapped[dict] = mapped_column(JSON, default=lambda: {
        "email": "urn:oid:0.9.2342.19200300.100.1.3",
        "display_name": "urn:oid:2.16.840.1.113730.3.1.241",
        "first_name": "urn:oid:2.5.4.42",
        "last_name": "urn:oid:2.5.4.4",
    })

    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    app: Mapped["App"] = relationship("App")
