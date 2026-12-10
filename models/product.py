import uuid
from datetime import datetime
from sqlalchemy import String, Integer, Boolean, DateTime, Text, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    app_id: Mapped[str] = mapped_column(String(36), ForeignKey("apps.id"), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    tagline: Mapped[str | None] = mapped_column(String(256), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str] = mapped_column(String(32), default="1.0.0")
    price_cents: Mapped[int] = mapped_column(Integer)
    currency: Mapped[str] = mapped_column(String(3), default="usd")
    purchase_type: Mapped[str] = mapped_column(String(32), default="one_time")
    billing_interval: Mapped[str | None] = mapped_column(String(16), nullable=True)
    stripe_product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    stripe_price_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Generic multi-PSP product catalog mapping: {provider_name: {product_id, price_id, ...}}
    default_payment_provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    provider_ids: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Per-product license-key prefix (NXT-28). When set, license keys for this
    # product are branded <PREFIX>-XXXX-XXXX-XXXX; falls back to the global
    # BASTION_LICENSE_KEY_PREFIX when null. The multi-tenant-SaaS branding form.
    license_key_prefix: Mapped[str | None] = mapped_column(String(16), nullable=True)
    download_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    download_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    download_filename: Mapped[str | None] = mapped_column(String(255), nullable=True)
    update_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    changelog: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    features: Mapped[list | None] = mapped_column(JSON, nullable=True)
    system_requirements: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    app: Mapped["App"] = relationship("App", foreign_keys=[app_id])
    licenses: Mapped[list["License"]] = relationship(
        "License", primaryjoin="Product.app_id == License.app_id",
        foreign_keys="License.app_id", viewonly=True
    )
