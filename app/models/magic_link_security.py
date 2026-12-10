"""Consumed magic-link JTI ledger.

Persisted (not in-memory) so a used magic link is rejected cross-worker and
across restarts. ``jti`` is the primary key, so consuming a link is an atomic
INSERT and a duplicate INSERT (a replay) raises IntegrityError.
"""
from sqlalchemy import DateTime, Float, String, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base

class MagicLinkUsedJti(Base):
    __tablename__ = "magic_link_used_jti"

    jti: Mapped[str] = mapped_column(String(255), primary_key=True)
    expires_epoch: Mapped[float] = mapped_column(Float, nullable=False)
    used_at = mapped_column(DateTime, server_default=func.now(), nullable=False)
