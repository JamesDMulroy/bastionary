"""SQLAlchemy models for feature flags, overrides, and segment rules."""

import uuid
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, Integer, JSON, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class FeatureFlagModel(Base):
    __tablename__ = "feature_flags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    code: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(256))
    description: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    flag_type: Mapped[str] = mapped_column(String(32), default="boolean")  # boolean | percentage | segment
    tiers: Mapped[list] = mapped_column(JSON, default=lambda: ["pro", "enterprise"])
    rollout_percentage: Mapped[int] = mapped_column(Integer, default=100)
    segment_rules: Mapped[list] = mapped_column(JSON, default=list)
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class FeatureFlagOverride(Base):
    __tablename__ = "feature_flag_overrides"
    __table_args__ = (
        UniqueConstraint("flag_code", "user_id", name="uq_override_flag_user"),
        UniqueConstraint("flag_code", "team_id", name="uq_override_flag_team"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    flag_code: Mapped[str] = mapped_column(String(128), index=True)
    # Either user_id or team_id will be set, not both
    user_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    team_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
