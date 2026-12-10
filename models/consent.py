"""Consent tracking models — GDPR-compliant consent type catalog + per-user decisions."""

import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, Integer, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class ConsentType(Base):
    """Defines a type of consent (e.g., marketing emails, analytics, terms of service)."""
    __tablename__ = "consent_types"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[str] = mapped_column(String(1024), default="")
    version: Mapped[int] = mapped_column(Integer, default=1)
    required: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class UserConsent(Base):
    """Per-user consent decision for a specific consent type + version (append-only audit trail)."""
    __tablename__ = "user_consents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    consent_type_id: Mapped[str] = mapped_column(String(36), ForeignKey("consent_types.id"), index=True)
    consent_code: Mapped[str] = mapped_column(String(64))
    version_at_grant: Mapped[int] = mapped_column(Integer)
    granted: Mapped[bool] = mapped_column(Boolean)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    granted_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
