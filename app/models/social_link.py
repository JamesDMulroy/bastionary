"""SocialLink model — tracks all OAuth providers linked to a user account."""

import uuid
from datetime import datetime

from database import Base
from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship


class SocialLink(Base):
    """One row per (user, provider) pair. A user may link multiple OAuth providers."""
    __tablename__ = "social_links"
    __table_args__ = (UniqueConstraint("user_id", "provider", name="uq_social_link_user_provider"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(32))        # google, github, discord, …
    provider_id: Mapped[str] = mapped_column(String(255))    # provider-side user ID
    provider_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
