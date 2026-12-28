"""OAuth consent grant model — remembered scope approvals per user+client."""

import uuid
from datetime import datetime

from database import Base
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column


class OAuthConsentGrant(Base):
    """Remembered OAuth consent: user approved these scopes for this client."""
    __tablename__ = "oauth_consent_grants"
    __table_args__ = (
        UniqueConstraint("user_id", "client_id", name="uq_consent_user_client"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True)
    client_id: Mapped[str] = mapped_column(String(64), index=True)
    scopes: Mapped[str] = mapped_column(String(1024))  # space-separated approved scopes
    remembered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
