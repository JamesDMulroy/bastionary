"""Organization branding service used by admin and managed login flows."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Mapped, mapped_column

from database import Base
from utils.errors import NotFoundError


class BrandingConfig(Base):
    __tablename__ = "branding_configs"
    __table_args__ = (UniqueConstraint("org_id", name="uix_branding_org_id"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    org_id: Mapped[str] = mapped_column(String(36), ForeignKey("organizations.id"), index=True)
    logo_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    primary_color: Mapped[str] = mapped_column(String(32), default="#3B82F6")
    secondary_color: Mapped[str | None] = mapped_column(String(32), nullable=True)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    custom_css: Mapped[str | None] = mapped_column(String(4000), nullable=True)
    favicon_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    font_family: Mapped[str | None] = mapped_column(String(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


_DEFAULTS = {
    "logo_url": None,
    "favicon_url": None,
    "primary_color": "#3B82F6",
    "secondary_color": "#0F172A",
    "company_name": None,
    "custom_css": None,
    "font_family": None,
}


def branding_to_dict(branding: BrandingConfig) -> dict:
    return {
        "id": branding.id,
        "org_id": branding.org_id,
        "logo_url": branding.logo_url,
        "favicon_url": branding.favicon_url,
        "primary_color": branding.primary_color,
        "secondary_color": branding.secondary_color,
        "company_name": branding.company_name,
        "custom_css": branding.custom_css,
        "font_family": branding.font_family,
        "updated_at": branding.updated_at.isoformat() if branding.updated_at else None,
    }


async def get_or_create_branding(db: AsyncSession, org_id: str) -> BrandingConfig:
    result = await db.execute(select(BrandingConfig).where(BrandingConfig.org_id == org_id))
    branding = result.scalar_one_or_none()
    if branding:
        return branding
    branding = BrandingConfig(org_id=org_id, **_DEFAULTS)
    db.add(branding)
    await db.flush()
    await db.refresh(branding)
    return branding


async def get_branding(db: AsyncSession, org_id: str) -> BrandingConfig:
    result = await db.execute(select(BrandingConfig).where(BrandingConfig.org_id == org_id))
    branding = result.scalar_one_or_none()
    if not branding:
        raise NotFoundError("BrandingConfig", org_id)
    return branding


async def update_branding(db: AsyncSession, org_id: str, updates: dict) -> BrandingConfig:
    branding = await get_or_create_branding(db, org_id)
    for field, value in updates.items():
        if hasattr(branding, field):
            setattr(branding, field, value)
    await db.flush()
    await db.refresh(branding)
    return branding


async def reset_branding(db: AsyncSession, org_id: str) -> BrandingConfig:
    return await update_branding(db, org_id, _DEFAULTS.copy())
