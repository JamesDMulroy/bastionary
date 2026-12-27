"""A short-lived right to mint download links for one licence (see app/sales/downloads.py).

A row is made when a checkout is fulfilled (``checkout_session_id`` set, no
token yet) or when a licence key is exchanged (no session). The token itself
is never stored: only its SHA-256, so a database read cannot be replayed.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class DownloadEntitlement(Base):
    __tablename__ = "download_entitlements"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    checkout_session_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    token_hash: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    product_slug: Mapped[str] = mapped_column(String(128), nullable=False)
    license_id: Mapped[str] = mapped_column(String(36), ForeignKey("licenses.id"), index=True, nullable=False)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    redemption_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
