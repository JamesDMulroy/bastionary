"""In-app survey answers and issue reports (FEEDBACK.SUBMIT).

The licence key is never stored: only its SHA-256 (key_hash) and, when it
matches a real licence, that licence's id. The client IP is stored only as an
HMAC.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (Index("ix_feedback_product_created", "product_slug", "created_at"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_slug: Mapped[str] = mapped_column(String(128), nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    message: Mapped[str] = mapped_column(Text, nullable=False, default="")
    app_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    license_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    key_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    ip_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="new", server_default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
