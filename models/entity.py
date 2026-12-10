"""Entity model — per-tenant arbitrary JSON entities.

Implements [PLANNED] Entity CRUD basics (FusionAuth Entity Management
parallel: servers, sensors, services as identity subjects). Designed so
human-User and non-human-Entity records stay strictly separate while
sharing the existing tenant/team scoping.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import String, DateTime, ForeignKey, Index, JSON, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class Entity(Base):
    """A non-human identity record (server, sensor, IoT device, service, bot).

    `entity_type` is a free-form string indexed for type-bucketed listing.
    `data` is a JSON blob owned by the caller; Bastionary does not interpret it.
    """

    __tablename__ = "entities"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id: Mapped[str] = mapped_column(String(64), index=True, default="default")
    entity_type: Mapped[str] = mapped_column(String(64), index=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    created_by: Mapped[str | None] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("ix_entities_tenant_type", "tenant_id", "entity_type"),
    )
