"""One row per launch-offer licence (LICENSE.CLAIM_LAUNCH_OFFER, see app/sales/launch_offer.py).

Concurrency safety is enforced by the database, not by application locks:
(product_slug, seq) is unique, so two claims that read the same count cannot
both take the same slot, and (product_slug, email) is unique, so one email
claims once per product. ``seq`` runs 1..limit.
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class LaunchOfferClaim(Base):
    __tablename__ = "launch_offer_claims"
    __table_args__ = (
        UniqueConstraint("product_slug", "seq", name="uq_launch_offer_product_seq"),
        UniqueConstraint("product_slug", "email", name="uq_launch_offer_product_email"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    product_slug: Mapped[str] = mapped_column(String(128), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    license_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), nullable=False)
