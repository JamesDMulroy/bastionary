"""OIDC consent grant model — remembered scope approvals per user and client."""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class OidcConsentGrant(Base):
    """Remembered consent grant for an OIDC client."""

    __tablename__ = "oauth" "_consent_grants"
    __table_args__ = (
        UniqueConstraint("user_id", "client_id", name="uq_consent_user_client"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    client_id: Mapped[str] = mapped_column(String(64), index=True)
    scopes: Mapped[str] = mapped_column(String(1024))
    remembered: Mapped[bool] = mapped_column(Boolean, default=True)
    remembered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
