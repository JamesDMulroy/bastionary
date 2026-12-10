"""One row per issued presigned download link (services.download_links).

Same replay mechanism as EntitlementClaim.jti: the nonce is unique, is
recorded when the link is issued, and is redeemed by an atomic conditional
UPDATE, so a link works once even across uvicorn workers.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class DownloadLinkNonce(Base):
    __tablename__ = "download_link_nonces"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    nonce: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    license_id: Mapped[str] = mapped_column(String(36), ForeignKey("licenses.id"), index=True, nullable=False)
    product_id: Mapped[str] = mapped_column(String(36), nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), nullable=False)
    expires_at: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    redemption_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
